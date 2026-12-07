Portable Ghidra 12.1.2 + Infineon C166 module v1.2.2

This bundle is isolated under this directory. No system installation and no persistent PATH change were made.

Headless batch file:
  ghidra_12.1.2_PUBLIC\support\analyzeHeadless.bat

Portable JDK:
  jdk-21.0.12.1+1\bin\java.exe

The Ghidra-local support\launch.properties pins JAVA_HOME_OVERRIDE to this bundle's Temurin JDK (using the current Windows 8.3 path). This is needed because the system PATH resolves Oracle Java 8 first. The local .user-profile directory is intended for process-scoped USERPROFILE so Ghidra settings stay in this bundle. No global environment variables or PATH were changed.

For subprocess use, set JAVA_HOME to the local JDK and USERPROFILE to .user-profile for the child process. Keep stdin=DEVNULL so the batch file cannot wait at its double-click pause. Use Windows 8.3 short paths for the Ghidra, JDK, profile and input paths; the parent folder contains Š and the PATH-selected bootstrap Java is Java 8.

Installed extension:
  ghidra_12.1.2_PUBLIC\Ghidra\Extensions\c166-ghidra-module

Language IDs from c166.ldefs:
  C166:LE:16:default      Infineon C167CR, compiler spec tasking
  C166:CS:LE:16:default  Infineon C167CS Dual CAN, compiler spec tasking

The extension archive contains the GitHub skill at:
  ghidra_12.1.2_PUBLIC\Ghidra\Extensions\c166-ghidra-module\.agents\skills\ghidra-headless\SKILL.md

See manifest.json for official download URLs, metadata endpoints, verified sizes and SHA-256 values. Setup validation ran Java -version and the headless CLI help only. No firmware was imported or analyzed.