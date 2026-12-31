"""Read-only validation of trusted HomeCore ZIP snapshots before recovery."""
import argparse
import hashlib
import hmac
import json
import os
import re
import sqlite3
import stat
import tempfile
import zipfile
import zlib
from pathlib import Path
from contextlib import closing

from core import DataError, valid_name, MAX_FILE, MAX_SNAPSHOT

MAX_TOTAL_BYTES = MAX_SNAPSHOT
MAX_ARCHIVE_BYTES = 520 * 1024**2
MAX_README_BYTES = 1024**2
MAX_ENTRIES = 10000
CHUNK = 1024**2

class BackupVerificationError(ValueError):
    """The snapshot did not pass validation."""


def _entry_kind(info):
    name = info.filename
    # ZipInfo truncates on NUL; inspect the original as well.
    if name != info.orig_filename or info.is_dir() or info.flag_bits & 1:
        raise BackupVerificationError("Disallowed archive entry.")
    mode = stat.S_IFMT(info.external_attr >> 16)
    if mode not in (0, stat.S_IFREG) or info.external_attr & 0x10:
        raise BackupVerificationError("Archive contains a non-regular file.")
    if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
        raise BackupVerificationError("Unsupported compression.")
    if name == 'homecore.sqlite3':
        return 'database', MAX_TOTAL_BYTES
    if name == 'README.txt':
        return 'readme', MAX_README_BYTES
    parts = name.split('/')
    if len(parts) != 2 or parts[0] not in ('files', 'knowledge'):
        raise BackupVerificationError("Unexpected archive path.")
    try:
        valid_name(parts[1])
    except DataError:
        raise BackupVerificationError("Invalid archive file name.") from None
    if parts[0] == 'knowledge' and (not parts[1].lower().endswith('.md') or parts[1].startswith('.')):
        raise BackupVerificationError("Unexpected knowledge entry.")
    return ('files' if parts[0] == 'files' else 'notes'), MAX_FILE if parts[0] == 'files' else MAX_TOTAL_BYTES


def _check_database(path):
    # A private temporary copy is never opened for writing or placed in live data.
    with path.open('rb') as binary:
        if binary.read(16) != b'SQLite format 3\x00':
            raise BackupVerificationError("Snapshot database is not SQLite.")
    required = {'subscriptions': {'id','name','kopecks','cycle','renewal','active'},
                'settings': {'key','value'}}
    try:
        with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1', uri=True)) as db:
            db.execute('PRAGMA query_only=ON')
            db.execute('PRAGMA trusted_schema=OFF')
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for table, columns in required.items():
                if table not in tables:
                    raise BackupVerificationError("Required HomeCore tables are missing.")
                actual = {r[1] for r in db.execute(f'PRAGMA table_info({table})')}
                if not columns <= actual:
                    raise BackupVerificationError("Required HomeCore columns are missing.")
            if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                raise BackupVerificationError("SQLite integrity check failed.")
    except sqlite3.Error:
        raise BackupVerificationError("SQLite could not be validated.") from None


def verify_backup(path, expected_sha256=None):
    """Return counts and digest, or raise BackupVerificationError; no live data changes."""
    if expected_sha256 is not None and (not isinstance(expected_sha256,str) or not re.fullmatch(r'[0-9a-fA-F]{64}',expected_sha256)):
        raise BackupVerificationError("Expected SHA-256 must contain exactly 64 hexadecimal characters.")
    try:
        with Path(path).open('rb') as source:
            size = os.fstat(source.fileno()).st_size
            if not 0 < size <= MAX_ARCHIVE_BYTES:
                raise BackupVerificationError("Archive exceeds the permitted size or is empty.")
            digest = hashlib.sha256()
            hashed = 0
            while chunk := source.read(CHUNK):
                hashed += len(chunk)
                if hashed > MAX_ARCHIVE_BYTES:
                    raise BackupVerificationError("Archive exceeds the permitted size.")
                digest.update(chunk)
            hexdigest = digest.hexdigest()
            if expected_sha256 and not hmac.compare_digest(hexdigest,expected_sha256.lower()):
                raise BackupVerificationError("SHA-256 mismatch.")
            source.seek(0)
            with zipfile.ZipFile(source) as archive, tempfile.TemporaryDirectory() as work:
                entries = archive.infolist()
                if not 2 <= len(entries) <= MAX_ENTRIES:
                    raise BackupVerificationError("Invalid archive entry count.")
                seen = set(); classified=[]; total=0
                for info in entries:
                    folded = info.filename.casefold()
                    if folded in seen:
                        raise BackupVerificationError("Duplicate archive entry.")
                    seen.add(folded)
                    kind, limit = _entry_kind(info)
                    if info.file_size < 0 or info.file_size > limit:
                        raise BackupVerificationError("Archive member exceeds its size limit.")
                    if kind != 'readme':
                        total += info.file_size
                    if total > MAX_TOTAL_BYTES:
                        raise BackupVerificationError("Snapshot exceeds its uncompressed size limit.")
                    classified.append((info,kind,limit))
                if not {'homecore.sqlite3','readme.txt'} <= seen:
                    raise BackupVerificationError("Required snapshot files are missing.")
                db_copy = Path(work)/'verify.sqlite3'
                counts={'files':0,'notes':0}
                streamed_total=0
                for info,kind,limit in classified:
                    member_total=0
                    # Never create paths using archive names. Stream the database alone.
                    with archive.open(info) as member:
                        target = db_copy.open('xb') if kind=='database' else None
                        try:
                            while chunk := member.read(CHUNK):
                                member_total += len(chunk)
                                if kind!='readme':
                                    streamed_total+=len(chunk)
                                if member_total > limit or streamed_total > MAX_TOTAL_BYTES:
                                    raise BackupVerificationError("Snapshot exceeds its streamed size limit.")
                                if target is not None:
                                    target.write(chunk)
                        finally:
                            if target is not None:
                                target.close()
                    if member_total != info.file_size:
                        raise BackupVerificationError("Archive member size mismatch.")
                    if kind in counts:
                        counts[kind]+=1
                _check_database(db_copy)
                # Rehash the same open file to detect changes during verification.
                source.seek(0)
                final_digest=hashlib.sha256(); final_size=0
                while chunk := source.read(CHUNK):
                    final_size+=len(chunk)
                    if final_size > MAX_ARCHIVE_BYTES:
                        raise BackupVerificationError("Archive changed during validation.")
                    final_digest.update(chunk)
                if final_size!=hashed or final_digest.hexdigest()!=hexdigest:
                    raise BackupVerificationError("Archive changed during validation.")
                return {'valid':True,'sha256':hexdigest,'files':counts['files'],'notes':counts['notes'],
                        'sqlite':'ok','uncompressed_bytes':total}
    except BackupVerificationError:
        raise
    except (OSError,ValueError,RuntimeError,zipfile.BadZipFile,zlib.error,NotImplementedError):
        # Do not place paths, file contents or untrusted names in output.
        raise BackupVerificationError("Unable to read or validate the snapshot.") from None


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot',type=Path)
    parser.add_argument('--sha256',help='expected SHA-256 digest from a trusted source')
    parser.add_argument('--json',action='store_true',help='machine-readable report')
    args=parser.parse_args()
    try:
        result=verify_backup(args.snapshot,args.sha256)
    except BackupVerificationError as exc:
        result={'valid':False,'error':str(exc)}
        print(json.dumps(result) if args.json else 'INVALID: '+result['error'])
        return 1
    print(json.dumps(result) if args.json else
          f"VALID | SHA-256: {result['sha256']} | files: {result['files']} | notes: {result['notes']} | SQLite: ok")
    return 0


if __name__=='__main__':
    raise SystemExit(main())
