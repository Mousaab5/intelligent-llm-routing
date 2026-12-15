# Phase 3.1 | Local specialist benchmark

Original V1 prompt, same ordered 55 BIRD questions and generation settings. Added an optional model_names argument to benchmark.run, retaining the original defaults. [specialists.py](specialists.py) verifies the pilot, tests each installed specialist and checks prompt hashes after generation. Each saved prediction uses the existing row-set comparison. This ignores duplicates and order. These are development results on one database snapshot.

## Checkpoint

Qwen 2.5 Coder 3B completed 55 predictions. 31 failed to execute or were rejected and 24 ran but returned different results. The original 3B ran 20 and matched zero. Both scored zero. No evidence of reduced cost at equivalent acceptable quality.

## Commands and incident history

The earlier terminal session was interrupted and the command recorder later reset during a long wait. This is a reconstruction of operations, not a verbatim transcript of every prior shell invocation. Source edits are preserved directly in benchmark.py and specialists.py.

1. Checked the workspace and available disk space. Confirmed the two historical models. Started the three downloads in order.
2. Added the model parameter and saved the specialist runner in PowerShell using Set-Content and a Python pathlib edit. Started the runner. An interruption stopped the first download with no scores saved.
3. Checked Ollama inventory, partial files, battery and running processes. Restarted via the localhost Ollama /api/pull endpoint with streaming and three attempts in a Python thread. Started specialists.py --run after the first model became available. Its predictions were flushed individually.
4. Inspected summed partial chunk progress and redacted Ollama logs after progress regressed. The sandbox LOCALAPPDATA path did not contain the log, so used the home directory path. Found DNS errors and connection resets. DNS briefly resolved. Retried using a separate Python download loop with up to six attempts and 30 seconds between failures. The waiting runner timed out after an hour. The earlier 3B rows can be reused.
5. A long tool wait timed out. Checked files and process state before further action. All models use local inference. No external inference, training or remote repository operations.

Equivalent PowerShell commands from the project directory:

~~~powershell
Get-Location
Get-ChildItem results
Get-Command ollama
Get-PSDrive C
ollama list
Get-Process python,ollama
Get-ChildItem "$HOME/.ollama/models/blobs" -Filter '*partial*'
Get-Content "$HOME/AppData/Local/Ollama/server.log" -Tail 6 | ForEach-Object { $_ -replace 'https://[^"]+', '<url>' }
[System.Net.Dns]::GetHostAddresses("registry.ollama.ai")
ollama pull qwen2.5-coder:3b
ollama pull qwen2.5-coder:7b
ollama pull sqlcoder:7b
.\.venv\Scripts\python.exe specialists.py --run
.\.venv\Scripts\python.exe specialists.py
~~~

The last command regenerates results/specialists.md once all files exist. Check manifests before comparing. Latency includes different power conditions and concurrent downloads. No financial savings were measured.
