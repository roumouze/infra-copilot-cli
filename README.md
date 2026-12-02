# Infra Copilot CLI

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![PowerShell](https://img.shields.io/badge/PowerShell-Windows-5391FE?logo=powershell&logoColor=white)
![Gemini API](https://img.shields.io/badge/AI-Gemini%20API-8E75B2?logo=googlegemini&logoColor=white)
![Rich](https://img.shields.io/badge/UI-Rich%20CLI-brightgreen)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

**Infra Copilot CLI** (Smart IT Infrastructure Assistant) is an interactive, terminal-based dashboard for Network and Systems Administrators. It combines **Python**, **PowerShell**, and the **Google Gemini API** to automate Cisco IOS configuration generation, detect anomalies in infrastructure logs, and monitor local Windows system health in real time.

---

## Features

### 1. AI Network Configurator (Cisco IOS / GNS3)
- Translates natural language requests (English, French, or Darija) into ready-to-paste **Cisco IOS CLI** commands.
- Uses structured JSON schemas to output:
  - Target device type & configuration summary
  - Production-ready Cisco IOS commands (`enable`, `configure terminal`, `write memory`)
  - Verification commands (`show vlan brief`, `show running-config`, etc.)
  - Assumptions and operational warnings
- Supports one-click clipboard copy and export to `.txt` in `outputs/`.

### 2. Log Parser & Anomaly Detection
- Analyzes **Cisco IOS syslogs**, **Windows Event Logs**, **Linux syslogs**, and **Apache/Nginx logs**.
- Pre-filters large log files to prioritize critical patterns (`error`, `fail`, `flap`, `denied`, `timeout`, `attack`).
- Detects incidents such as interface flapping, OSPF/BGP drops, and SSH brute-force attacks.
- Outputs severity level (`LOW` / `MEDIUM` / `HIGH` / `CRITICAL`), root cause analysis, exact remediation commands, and exportable Markdown reports.

### 3. Local System Diagnostics (Windows PowerShell)
- Executes a local PowerShell health-check script (`diagnostics/ps_scripts/health_check.ps1`) with zero external dependencies.
- Collects and displays live metrics in a **Rich** terminal dashboard:
  - Hostname, OS version, Uptime, CPU & RAM usage
  - Fixed disk capacity and free space
  - Stopped automatic Windows services
  - Recent Critical/Error entries from the Windows System Event Log
- Optional one-click **AI Health Diagnosis** via Gemini with tailored PowerShell remediation commands.

---

## Project Structure

```text
infra-copilot-cli/
├── main.py                         # Interactive CLI entry point (--debug, --version)
├── core/
│   ├── ai_engine.py                # Gemini API client wrapper (structured JSON + timeouts)
│   ├── config_generator.py         # Module 1: AI Network Configurator
│   ├── prompts.py                  # System prompts & JSON response schemas
│   ├── settings.py                 # Validated .env configuration loader
│   ├── strings.py                  # Localized UI strings
│   ├── ui.py                       # Rich UI helpers
│   └── utils.py                    # Logging, OS detection, stdio setup
├── diagnostics/
│   ├── log_analyzer.py             # Module 2: Log Parser & Anomaly Detection
│   ├── ps_bridge.py                # Module 3: Python-to-PowerShell bridge
│   └── ps_scripts/
│       └── health_check.ps1        # Live Windows metrics collector (JSON output)
├── samples/
│   └── cisco_syslog_sample.log     # Sample Cisco syslog for testing Module 2
├── outputs/                        # Generated configs, Markdown reports, and logs (gitignored)
├── .env.example                    # Environment variable template
├── requirements.txt                # Python dependencies
└── README.md
```

---

## Prerequisites

- **Python 3.10+**
- **Windows 10/11** with PowerShell 5.1+ (required for Module 3; Modules 1 & 2 are cross-platform)
- A **Google Gemini API Key** from [Google AI Studio](https://aistudio.google.com/)

---

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/<YOUR_USERNAME>/infra-copilot-cli.git
   cd infra-copilot-cli
   ```

2. **Create and activate a virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   Copy `.env.example` to `.env` and add your Gemini API key:
   ```env
   GEMINI_API_KEY=your_actual_gemini_api_key_here
   GEMINI_MODEL=gemini-3.8-flash
   ```

---

## Usage

Launch the interactive dashboard:

```powershell
python main.py
```

Run in debug mode (verbose logging to `outputs/app.log` and full tracebacks on screen):

```powershell
python main.py --debug
```

You can also run individual modules directly:

```powershell
python -m core.config_generator     # Module 1
python -m diagnostics.log_analyzer  # Module 2
python -m diagnostics.ps_bridge     # Module 3
```

---

## Security

- API keys are loaded exclusively from `.env` and never hardcoded or logged.
- `.env` and `outputs/` are excluded via `.gitignore`.
- Generated network configurations are displayed for review before manual deployment (no blind push to production devices).

---

## Roadmap

- [ ] Direct clipboard/text paste option in the Log Analyzer (Module 2)
- [ ] Optional SSH deployment to lab devices via Netmiko
- [ ] Cross-platform Linux health monitoring script (Bash)

---

## License

This project is licensed under the MIT License.