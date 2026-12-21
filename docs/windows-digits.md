# Offline Windows speech check

Run from the repository root in PowerShell on Windows with the en-US desktop speech recognizer and a project .venv. No microphone or web speech service is used.

Use recordings 0_jackson_0.wav through 9_jackson_0.wav in one local folder from [Free Spoken Digit Dataset, Jakobovski and contributors, speaker Jackson](https://github.com/Jakobovski/free-spoken-digit-dataset/tree/26eb9aaf76e81b692f806f9140c2d2777410d7a1/recordings), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The script verifies the SHA-256 digest of each original file before recognition. No audio is distributed here.

```powershell
.\tests\windows_digits.ps1 -Folder 'D:\Virtual\Setup\Downloads\FSDD-26eb9aaf-jackson'
```

The recognizer chooses from the ten English digit names. VoiceCore scores each single-word reference against the recognized text, counting empty responses as deletions. Since each reference has one word, mean WER equals total errors divided by ten.

On MS-1033-80-DESK, four of ten recordings were recognized correctly (zero, one, four, nine). Six produced no hypothesis. WER was 0.60 with zero substitutions. These are unmodified, tightly trimmed 8 kHz clips from one speaker. Results depend on the installed recognizer. This small integration check does not measure Persian transcription accuracy or unconstrained dictation.
