---
# A record of the cloud scheduled task that builds [AI] issues in this repo. It doesn't sync: change
# this file first, then ask Claude to update the live task (claude.ai/code/routines) to match.
name: workflow-lab-build-next-issue
repository: David-LiCause/workflow-lab
schedule: "7 7 * * *"
timezone: America/New_York
model: claude-sonnet-5-6
environment: full-network-access
connectors: none
tools: [Bash, Read, Write, Edit, Glob, Grep, Skill]
---
Run the build-next-issue skill. Nobody is available to answer questions.
