# Security

Godot Studio for Claude Code is a set of agents, skills and helper scripts that run locally inside Claude Code.

## How secrets are handled

- Scripts read keys from environment variables by reference and never print them; `bin/img-gen.sh` masks its own output.
- No agent pushes code, publishes, uploads to Steam or spends money on its own: those steps are prepared and left to you.
- Nothing in this repository sends data anywhere except the image API you configure yourself (`INSTALL.md` §6).

## Reporting a vulnerability

Please use GitHub private vulnerability reporting: open the repository on GitHub, go to the **Security** tab and choose **Report a vulnerability**. Do not open a public issue for security problems and do not include real credentials in reports. You can expect an acknowledgement within a few days.
