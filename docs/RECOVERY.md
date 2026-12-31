# Verify before recovery / Проверка перед восстановлением

The verifier opens your own trusted HomeCore snapshot read-only. It checks allowed paths and duplicate names, member type and size, streamed ZIP CRCs, SHA-256, and the SQLite database structure and `PRAGMA quick_check` on a private temporary copy. It does not extract files to the destination or start the application.

```sh
python backup_verify.py /path/to/snapshot.zip
python backup_verify.py /path/to/snapshot.zip --sha256 <recorded-trusted-digest>
python backup_verify.py /path/to/snapshot.zip --json
```

Exit 0 = validation passed; 1 = invalid/unreadable snapshot; 2 = command syntax error. Expected SHA-256 must come from a trusted copy or your recorded digest, not a random website. A freshly calculated checksum identifies bytes but does not authenticate origin.

The supported snapshot format contains `homecore.sqlite3`, `README.txt` and regular files only under the flat `files/` and root `knowledge/` directories. Explicit directory entries, nested folders, unknown paths, encrypted/unsupported members, symlinks, case-insensitive duplicates and zip paths that cannot be represented safely are rejected. Limits: archive 520 MiB, expanded data 512 MiB plus README up to 1 MiB, at most 10,000 entries. The database is copied into a temporary directory, opened read-only, then removed. Use adequate free space. These checks are designed for your own backups, not a general-purpose sandbox for arbitrary hostile archives.

## Recovery drill

1. Save a snapshot and record the verifier's SHA-256.
2. Copy the file to another physical device, run the verifier again with the recorded digest.
3. Extract the verified **trusted** snapshot into a new empty directory. Do not overwrite any live data.
4. Launch a second HomeCore instance with `--data <new-folder> --port 8791 --no-browser`. Confirm a known file, Markdown note and subscription. Stop only that instance. Keep the independent copy.
5. Record the results and limitations. A valid ZIP and database do not prove that the correct data was captured, that all external edits were included, or that a full disaster recovery succeeds. Docker/Jellyfin and Obsidian attachments/settings are out of scope.

## По-русски

Запусти `python backup_verify.py путь_к_копии.zip` (в Windows можно `py -3 backup_verify.py ...`). Код 0 и отметка VALID означают, что проверены допустимые пути, дубли имён, размеры, контрольные суммы записей ZIP, структура и целостность SQLite. Сравнение SHA-256 с ранее сохранённой контрольной суммой: добавь `--sha256 <хеш>`. Ключ `--json` выводит результат для автоматизации.

Проверка не меняет рабочие данные. Создаётся только временная копия базы для чтения. После проверки используй отдельный пустой каталог, отдельный порт и проверь известные файл, заметку и подписку. Проверенный снимок на том же диске всё равно не защищает от физического отказа диска.
