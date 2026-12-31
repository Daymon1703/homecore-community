# Backup runbook
1. Create a HomeCore snapshot and copy it to a different physical disk.
2. Keep the current data intact. Extract the trusted ZIP into a new empty directory.
3. Start an isolated instance with `--data` pointing to the restored folder and another loopback port.
4. Open a known file and Markdown note; compare a subscription record. Stop only the test instance.
5. Record the date, checksum, results, errors and remaining limitations.
