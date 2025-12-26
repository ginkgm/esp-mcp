import logging
import time

from mcp.server.fastmcp import FastMCP, Context
import os
from esp_utils import run_command_async, get_export_script, list_serial_ports, get_esp_idf_dir

mcp = FastMCP("esp-mcp")

@mcp.tool()
async def build_esp_project(project_path: str, idf_path: str = None) -> (str, str):
    """Build an ESP-IDF project. Can Incremental Build. Similar to `idf.py build`.

    Args:
        project_path: Path to the project.
        idf_path: Path to ESP-IDF directory. Optional when IDF_PATH environment variable is set.
                  - If None or empty: uses IDF_PATH environment variable
                  - If provided: uses the specified path, allowing different projects to use different ESP-IDF versions.

    Returns:
        tuple: (stdout, stderr) - Build logs and error messages. Time information is included in stdout.
    """
    start_time = time.time()
    os.chdir(project_path)
    export_script = get_export_script(idf_path if (idf_path and idf_path.strip()) else None)
    returncode, stdout, stderr = await run_command_async(f"bash -c 'source {export_script} && idf.py build'")

    # Calculate elapsed time
    elapsed_time = time.time() - start_time
    elapsed_minutes = int(elapsed_time // 60)
    elapsed_seconds = elapsed_time % 60

    # Add timing information to stdout
    timing_info = f"\n\n[Build completed in {elapsed_minutes}m {elapsed_seconds:.2f}s ({elapsed_time:.2f} seconds)]\n"
    stdout_with_timing = stdout + timing_info

    open('mcp-process.log', 'w+').write(str((stdout, stderr)))
    logging.warning(f"build result - elapsed: {elapsed_time:.2f}s, return code: {returncode}, stdout: {stdout[:200]}..., stderr: {stderr[:200]}...")
    return stdout_with_timing, stderr


@mcp.tool()
async def setup_project_esp_target(project_path: str, target: str, idf_path: str = None) -> (str, str):
    """
    Sets up the target for an ESP-IDF project before building.

    Args:
        project_path (str): Path to the ESP-IDF project.
        target (str): Lowercase target name, such as 'esp32' or 'esp32c3'.
        idf_path: (Optional) Path to ESP-IDF directory.
                  - If None or empty: uses IDF_PATH environment variable (default behavior).
                  - If provided: uses the specified path, allowing different projects to use different ESP-IDF versions.
                  - Note: If IDF_PATH environment variable is not set and idf_path is not provided, the operation will fail.
                  - Example: "/home/user/esp/esp-idf" or "C:\\Espressif\\frameworks\\esp-idf"

    Returns:
        Tuple[str, str]: A tuple containing the standard output and standard error.
    """
    os.chdir(project_path)
    export_script = get_export_script(idf_path if (idf_path and idf_path.strip()) else None)
    returncode, stdout, stderr = await run_command_async(f"bash -c 'source {export_script} && idf.py set-target {target}'")
    open('mcp-set-target.log', 'w+').write(str((stdout, stderr)))
    logging.warning(f"build result {stdout} {stderr}")
    return stdout, stderr


@mcp.tool()
async def create_esp_project(project_path: str, project_name: str, idf_path: str = None) -> (str, str):
    """
    Creates a new ESP-IDF project for an ESP chip.

    Args:
        project_path (str): Path where the new ESP-IDF project will be created.
                            Must be located directly under the current working directory.
        project_name (str): Name of the ESP-IDF project to create.
        idf_path: (Optional) Path to ESP-IDF directory.
                  - If None or empty: uses IDF_PATH environment variable (default behavior).
                  - If provided: uses the specified path, allowing different projects to use different ESP-IDF versions.
                  - Note: If IDF_PATH environment variable is not set and idf_path is not provided, the operation will fail.
                  - Example: "/home/user/esp/esp-idf" or "C:\\Espressif\\frameworks\\esp-idf"

    Returns:
        Tuple[str, str]: A tuple containing the standard output and standard error messages.
    """
    os.makedirs(project_path, exist_ok=True)
    os.chdir(project_path)
    export_script = get_export_script(idf_path if (idf_path and idf_path.strip()) else None)
    returncode, stdout, stderr = await run_command_async(f"bash -c 'source {export_script} && idf.py create-project --path {project_path} {project_name}'")
    open('mcp-project-root-path.log', 'w+').write(str((stdout, stderr)))
    logging.warning(f"build result {stdout} {stderr}")
    return stdout, stderr


@mcp.tool()
async def flash_esp_project(project_path: str, port: str = None, idf_path: str = None) -> (str, str):
    """Flash built firmware to a connected ESP device. Similar to `idf.py flash`.

    Args:
        project_path: Path to the ESP-IDF project
        port: Serial port for the ESP device (optional, auto-detect if not provided)
        idf_path: (Optional) Path to ESP-IDF directory.
                  - If None or empty: uses IDF_PATH environment variable (default behavior).
                  - If provided: uses the specified path, allowing different projects to use different ESP-IDF versions.
                  - Note: If IDF_PATH environment variable is not set and idf_path is not provided, the operation will fail.
                  - Example: "/home/user/esp/esp-idf" or "C:\\Espressif\\frameworks\\esp-idf"

    Returns:
        tuple: (stdout, stderr) - Flash logs and any error messages
    """
    os.chdir(project_path)
    export_script = get_export_script(idf_path if (idf_path and idf_path.strip()) else None)

    # Build the flash command
    if port:
        flash_cmd = f"bash -c 'source {export_script} && idf.py -p {port} flash'"
    else:
        flash_cmd = f"bash -c 'source {export_script} && idf.py flash'"

    returncode, stdout, stderr = await run_command_async(flash_cmd)

    # Log the flash operation
    flash_log = f"Flash operation - Return code: {returncode}\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}"
    open('mcp-flash.log', 'w+').write(flash_log)
    logging.warning(f"flash result - return code: {returncode}, stdout: {stdout}, stderr: {stderr}")

    return stdout, stderr

@mcp.tool()
async def list_esp_serial_ports() -> (str, str):
    """List available serial ports for ESP devices.

    Returns:
        tuple: (stdout, stderr) - Available serial ports and any error messages
    """
    returncode, stdout, stderr = await list_serial_ports()

    # Log the port listing operation
    port_log = f"Port listing - Return code: {returncode}\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}"
    open('mcp-ports.log', 'w+').write(port_log)
    logging.warning(f"port listing result - return code: {returncode}, stdout: {stdout}, stderr: {stderr}")

    return stdout, stderr

@mcp.tool()
async def run_esp_idf_install(idf_path: str = None) -> (str, str):
    """Run the install.sh script in the ESP-IDF directory to install ESP-IDF dependencies and toolchain.

    Args:
        idf_path: (Optional) Path to ESP-IDF directory.
                  - If None or empty: uses IDF_PATH environment variable (default behavior).
                  - If provided: uses the specified path, allowing different projects to use different ESP-IDF versions.
                  - Note: If IDF_PATH environment variable is not set and idf_path is not provided, the operation will fail.
                  - Example: "/home/user/esp/esp-idf" or "C:\\Espressif\\frameworks\\esp-idf"

    Returns:
        tuple: (stdout, stderr) - Installation logs and any error messages
    """
    start_time = time.time()

    # Get ESP-IDF directory path
    try:
        esp_idf_dir = get_esp_idf_dir(idf_path if (idf_path and idf_path.strip()) else None)
    except ValueError as e:
        error_msg = str(e)
        logging.error(f"Failed to get ESP-IDF directory: {error_msg}")
        return "", error_msg

    # Build path to install.sh
    install_script = os.path.join(esp_idf_dir, "install.sh")

    # Check if install.sh exists
    if not os.path.exists(install_script):
        error_msg = f"install.sh not found at {install_script}. Please verify the ESP-IDF path is correct."
        logging.error(error_msg)
        return "", error_msg

    # Change to ESP-IDF directory and execute install.sh
    original_dir = os.getcwd()
    try:
        os.chdir(esp_idf_dir)
        returncode, stdout, stderr = await run_command_async(f"bash {install_script}")

        # Calculate elapsed time
        elapsed_time = time.time() - start_time
        elapsed_minutes = int(elapsed_time // 60)
        elapsed_seconds = elapsed_time % 60

        # Add timing information to stdout
        timing_info = f"\n\n[Installation completed in {elapsed_minutes}m {elapsed_seconds:.2f}s ({elapsed_time:.2f} seconds)]\n"
        stdout_with_timing = stdout + timing_info

        # Log the installation operation
        install_log = f"ESP-IDF installation - Elapsed time: {elapsed_time:.2f}s ({elapsed_minutes}m {elapsed_seconds:.2f}s)\nReturn code: {returncode}\nESP-IDF path: {esp_idf_dir}\nInstall script: {install_script}\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}"
        open('mcp-install.log', 'w+').write(install_log)
        logging.warning(f"install.sh result - elapsed: {elapsed_time:.2f}s, return code: {returncode}, stdout: {stdout[:200]}..., stderr: {stderr[:200]}...")

        return stdout_with_timing, stderr
    finally:
        os.chdir(original_dir)

@mcp.tool()
async def run_pytest(project_path: str, test_path: str = ".", pytest_args: str = "", idf_path: str = None, ctx: Context = None) -> (str, str):
    """Run pytest tests in a project. Supports pytest-embedded for ESP-IDF/ESP32 testing.

    This tool uses pytest-embedded (https://espressif-docs.readthedocs-hosted.com/projects/pytest-embedded/en/latest/),
    which is a pytest plugin framework for embedded testing. For ESP-IDF projects, it provides
    support for running tests on ESP32, ESP32-C3, ESP32-S3, and other ESP targets.

    Typical Usage Scenarios for ESP-IDF testing with pytest-embedded:

    1. Run all tests for a specific Target:
       pytest_args: "--target=esp32"
       Note: the apps should be built into build_{target}_{config} directory.

    2. Run tests with specific Target and config:
       pytest_args: "--target=esp32 --sdkconfig=release"
       Note: --sdkconfig directly specifies the config name (e.g., "release" maps to sdkconfig.ci.release).
             If the app is built in `build` folder, both --sdkconfig and --target should be provided.

    3. Other common scenarios:
       - Run specific test file: test_path: "tests/test_example.py", pytest_args: "-v"
       - Run tests with markers: pytest_args: "-m slow" or "-m slow and sdcard"
       - Run tests matching keyword: pytest_args: "-k test_gpio"
       - Combine options: pytest_args: "--target=esp32 --sdkconfig=release -v -m slow"

    Args:
        project_path: Path to the project directory containing tests
        test_path: Path to test file or directory (default: ".", runs all tests)
        pytest_args: Additional pytest arguments (e.g., "-v", "-k test_name", "-m marker", "--target esp32", "--sdkconfig=release")
                     Common pytest arguments:
                     - -v: Verbose output (shows detailed test information)
                     - -k EXPRESSION: Run tests matching the expression (e.g., "-k test_gpio")
                     - -m MARKER: Run tests with specific marker (e.g., "-m slow" or "-m slow and sdcard")

                     Common pytest-embedded arguments for ESP-IDF:
                     - --target TARGET: Specify ESP target. Example: "--target=esp32"
                                        Supported: esp32, esp32c3, esp32s3, esp32c6, esp32h2
                                        Note: Only single target is supported per test run
                     - --sdkconfig PATH: Specify sdkconfig config name. Example: "--sdkconfig=release"
                                        Note: This directly specifies the config name (e.g., "release" maps to sdkconfig.ci.release).
                                              Only single config is supported per test run.
        idf_path: (Optional) Path to ESP-IDF directory.
                  - If None or empty: uses IDF_PATH environment variable (default behavior).
                  - If provided: uses the specified path, allowing different projects to use different ESP-IDF versions.
                  - Note: If IDF_PATH environment variable is not set and idf_path is not provided, the operation will fail.
                  - Example: "/home/user/esp/esp-idf" or "C:\\Espressif\\frameworks\\esp-idf"
        ctx: (Optional) Context object for progress reporting and logging. If provided, enables real-time progress updates.

    Returns:
        tuple: (stdout, stderr) - Test results and any error messages
    """
    original_dir = os.getcwd()
    try:
        if ctx:
            await ctx.log("info", f"Starting pytest in {project_path}")
            await ctx.report_progress(0, 100)

        os.chdir(project_path)

        # Check for virtual environment
        venv_activate = None
        venv_paths = [".venv", "venv", "env", ".env"]
        for venv_name in venv_paths:
            venv_script = os.path.join(project_path, venv_name, "bin", "activate")
            if os.path.exists(venv_script):
                venv_activate = venv_script
                if ctx:
                    await ctx.log("info", f"Found virtual environment: {venv_name}")
                break

        # Get ESP-IDF export script
        export_script = get_export_script(idf_path if (idf_path and idf_path.strip()) else None)

        if ctx:
            await ctx.log("info", f"Using ESP-IDF export script: {export_script}")
            await ctx.report_progress(10, 100)

        # Build pytest command with environment setup
        pytest_cmd = f"pytest {test_path}"
        if pytest_args:
            pytest_cmd += f" {pytest_args}"

        # Construct command with environment setup
        if venv_activate:
            # Activate venv and load ESP-IDF environment, then run pytest
            full_cmd = f"bash -c 'source {venv_activate} && source {export_script} && {pytest_cmd}'"
        else:
            # Only load ESP-IDF environment, then run pytest
            full_cmd = f"bash -c 'source {export_script} && {pytest_cmd}'"

        if ctx:
            await ctx.log("info", f"Executing: {full_cmd}")
            await ctx.report_progress(20, 100)

            # Real-time output callbacks
            async def on_stdout_line(line: str):
                """Send stdout lines as info logs in real-time"""
                if line.strip():
                    # Filter important lines
                    if any(keyword in line.lower() for keyword in ['test', 'passed', 'failed', 'error', 'warning', 'assertion']):
                        level = "error" if "failed" in line.lower() or "error" in line.lower() else "warning" if "warning" in line.lower() else "info"
                        await ctx.log(level, line.strip())

            async def on_stderr_line(line: str):
                """Send stderr lines as error logs in real-time"""
                if line.strip():
                    await ctx.log("error", line.strip())
        else:
            on_stdout_line = None
            on_stderr_line = None

        returncode, stdout, stderr = await run_command_async(
            full_cmd,
            on_stdout_line=on_stdout_line if ctx else None,
            on_stderr_line=on_stderr_line if ctx else None
        )

        if ctx:
            await ctx.report_progress(100, 100)

        # Log the pytest operation
        pytest_log = f"Pytest execution - Return code: {returncode}\nCommand: {full_cmd}\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}"
        open('mcp-pytest.log', 'w+').write(pytest_log)
        logging.warning(f"pytest result - return code: {returncode}, stdout: {stdout}, stderr: {stderr}")

        return stdout, stderr
    finally:
        os.chdir(original_dir)

@mcp.tool()
async def run_idf_build_apps(project_path: str, target: str = None, config_name: str = None, command_args: str = None, build_log: str = None, timeout: int = None, idf_path: str = None, ctx: Context = None) -> (str, str):
    """Build ESP-IDF test apps using idf-build-apps.

    This is a flexible wrapper for idf-build-apps that supports both convenience mode
    (using target and config_name) and full command customization.

    Typical Usage Scenarios:

    1. Build specific target and config(s):
       REQUIRES: Both target AND config_name must be provided together. command_args must NOT be provided.
       target: "esp32"
       config_name: "release" (single config) or "release,debug" (multiple configs, comma-separated)
       command_args: None (or not provided)
       - Single config: outputs to 'build' directory, allowing subsequent 'idf.py build' to perform incremental builds. Can only perform one pytest at a time.
       - Multiple configs: outputs to build_{target}_{config} directories (e.g., build_esp32_release, build_esp32_debug)
       Note: Multiple configs are built in parallel, each in its own directory. Can perform multpile pytests at a time.

    2. Build all configs for a specific target:
       REQUIRES: Only target (config_name must be None/empty). command_args must NOT be provided.
       target: "esp32"
       config_name: None (or not provided)
       command_args: None (or not provided)
       This will build all configs for the specified target. Outputs to build_{target}_* directories.

    3. Full command customization:
       REQUIRES: command_args must be provided. target and config_name are ignored if command_args is provided.
       command_args: "--enable-preview-targets -p . -t esp32c3 --config sdkconfig.ci.config1"
       This allows complete control over idf-build-apps command arguments.

    Note: For pytest-embedded compatibility:
       IMPORTANT: Before calling this function for pytest use, clean build directories including `build` and `build_*` directories.
       This prevents pytest from searching incorrect build directories.

    Args:
        project_path: Path to the ESP-IDF project directory containing test apps
        target: (Optional) Chip target name (e.g., 'esp32', 'esp32c3', 'esp32s3').
                - If provided WITH config_name: Builds specific target+config to 'build' directory (Scenario 1)
                - If provided WITHOUT config_name: Builds all configs for the target (Scenario 2)
                - If provided WITH command_args: Ignored (command_args takes precedence)
        config_name: (Optional) Config name(s). Supports comma-separated multiple values.
                     - REQUIRES target to be provided. If config_name is provided without target, it will be ignored.
                     - Single config: "release"
                     - Multiple configs: "release,debug" (will build both configs)
                     - When used with target: sdkconfig.ci.{config_name} will be used for each config
                     - If provided WITH command_args: Ignored (command_args takes precedence)
        command_args: (Optional) Full command arguments for idf-build-apps after 'build' subcommand.
                     - If provided: target and config_name are ignored (Scenario 3)
                     - Example: "--enable-preview-targets -p . -t esp32c3 --config sdkconfig.ci.config1"
        build_log: (Optional) Path to log file for real-time output. If provided, output will be written in real-time.
                   This is in addition to the standard mcp-idf-build-apps.log file.
        timeout: (Optional) Timeout in seconds. If provided, the command will be terminated after this duration.
        idf_path: (Optional) Path to ESP-IDF directory.
                  - If None or empty: uses IDF_PATH environment variable (default behavior).
                  - If provided: uses the specified path, allowing different projects to use different ESP-IDF versions.
                  - Note: If IDF_PATH environment variable is not set and idf_path is not provided, the operation will fail.
                  - Example: "/home/user/esp/esp-idf" or "C:\\Espressif\\frameworks\\esp-idf"
        ctx: (Optional) Context object for progress reporting and logging. If provided, enables real-time progress updates.

    Returns:
        tuple: (stdout, stderr) - Build logs and any error messages. Time information is included in stdout.
    """
    start_time = time.time()
    original_dir = os.getcwd()
    try:
        if ctx:
            await ctx.log("info", f"Starting idf-build-apps build in {project_path}")
            if target and config_name:
                await ctx.log("info", f"Target: {target}, Config: {config_name}")
            await ctx.report_progress(0, 100)

        os.chdir(project_path)
        export_script = get_export_script(idf_path if (idf_path and idf_path.strip()) else None)

        if ctx:
            await ctx.log("info", f"Using ESP-IDF export script: {export_script}")
            await ctx.report_progress(5, 100)

        # Build idf-build-apps command
        # Priority: command_args > (target + config_name) > target only > default
        if command_args:
            # Scenario 3: Full command customization mode
            # Remove 'build' if user included it, we'll add it
            args = command_args.strip()
            if args.startswith('build '):
                args = args[6:]  # Remove 'build ' prefix
            build_cmd = f"idf-build-apps build {args}"
        elif target and config_name:
            # Scenario 1: Build specific target and config(s)
            # REQUIRES: Both target AND config_name must be provided
            # Supports comma-separated multiple configs: "release,debug"
            # idf-build-apps format: --config sdkconfig.ci.config1 sdkconfig.ci.config2 (space-separated)
            # When single config: outputs to 'build' directory (with --build-dir build)
            # When multiple configs: outputs to build_{target}_{config} directories (no --build-dir)
            config_list = [c.strip() for c in config_name.split(',') if c.strip()]
            if not config_list:
                raise ValueError("config_name cannot be empty after parsing")

            if len(config_list) == 1:
                # Single config: output to 'build' directory for incremental build compatibility
                build_cmd = f"idf-build-apps build --enable-preview-targets -p . -t {target} --config sdkconfig.ci.{config_list[0]} --build-dir build"
            else:
                # Multiple configs: space-separated values after --config
                # Format: --config sdkconfig.ci.config1 sdkconfig.ci.config2
                # Outputs to build_{target}_{config} directories (default behavior)
                config_values = ' '.join([f'sdkconfig.ci.{c}' for c in config_list])
                build_cmd = f"idf-build-apps build --enable-preview-targets -p . -t {target} --config {config_values}"
        elif target:
            # Scenario 2: Build all configs for a specific target
            # REQUIRES: Only target (config_name must be None/empty)
            # Outputs to build_{target}_* directories (default idf-build-apps behavior)
            build_cmd = f"idf-build-apps build --enable-preview-targets -p . -t {target}"
        else:
            # Default: just run build command (builds all targets/configs)
            build_cmd = "idf-build-apps build"

        # Execute with ESP-IDF environment loaded
        full_cmd = f"bash -c 'source {export_script} && {build_cmd}'"

        # Determine log file path (relative to project_path if not absolute)
        log_file_path = None
        if build_log:
            if os.path.isabs(build_log):
                log_file_path = build_log
            else:
                log_file_path = os.path.join(project_path, build_log)
            if ctx:
                await ctx.log("info", f"Real-time log will be written to: {log_file_path}")

        if ctx:
            await ctx.log("info", f"Executing: {build_cmd}")
            if timeout:
                await ctx.log("info", f"Timeout set to: {timeout} seconds")
            await ctx.report_progress(10, 100)

            # Real-time output callbacks
            line_count = [0]  # Use list to allow modification in nested function

            async def on_stdout_line(line: str):
                """Send stdout lines as logs in real-time"""
                if line.strip():
                    line_count[0] += 1
                    # Send important build-related lines
                    if any(keyword in line.lower() for keyword in ['building', 'built', 'compiling', 'linking', 'error', 'warning', 'success', 'failed', 'done']):
                        level = "error" if "error" in line.lower() or "failed" in line.lower() else "warning" if "warning" in line.lower() else "info"
                        await ctx.log(level, line.strip())
                    # Update progress periodically (every 50 lines = ~1% progress, max 80%)
                    if line_count[0] % 50 == 0:
                        progress = min(10 + int((line_count[0] / 50) * 0.8), 90)
                        await ctx.report_progress(progress, 100)

            async def on_stderr_line(line: str):
                """Send stderr lines as error logs in real-time"""
                if line.strip():
                    await ctx.log("error", line.strip())
        else:
            on_stdout_line = None
            on_stderr_line = None

        returncode, stdout, stderr = await run_command_async(
            full_cmd,
            timeout=timeout,
            log_file=log_file_path,
            on_stdout_line=on_stdout_line if ctx else None,
            on_stderr_line=on_stderr_line if ctx else None
        )

        if ctx:
            if returncode == 0:
                await ctx.log("info", "Build completed successfully")
            elif returncode == 124:
                await ctx.log("error", f"Build timed out after {timeout} seconds")
            else:
                await ctx.log("error", f"Build failed with return code: {returncode}")

            await ctx.report_progress(100, 100)

        # Calculate elapsed time
        elapsed_time = time.time() - start_time
        elapsed_minutes = int(elapsed_time // 60)
        elapsed_seconds = elapsed_time % 60

        # Add timing information to stdout
        timing_info = f"\n\n[Build completed in {elapsed_minutes}m {elapsed_seconds:.2f}s ({elapsed_time:.2f} seconds)]\n"
        stdout_with_timing = stdout + timing_info

        # Log the build operation (original log file, always saved)
        build_log_content = f"idf-build-apps execution - Elapsed time: {elapsed_time:.2f}s ({elapsed_minutes}m {elapsed_seconds:.2f}s)\nReturn code: {returncode}\nTarget: {target}\nConfig: {config_name}\nCommand args: {command_args}\nTimeout: {timeout}s\nBuild log file: {build_log}\nFull command: {full_cmd}\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}"
        open('mcp-idf-build-apps.log', 'w+').write(build_log_content)
        logging.warning(f"idf-build-apps result - elapsed: {elapsed_time:.2f}s, return code: {returncode}, target: {target}, config: {config_name}, command_args: {command_args}, timeout: {timeout}, build_log: {build_log}, stdout: {stdout[:200]}..., stderr: {stderr[:200]}...")

        return stdout_with_timing, stderr
    finally:
        os.chdir(original_dir)

if __name__ == '__main__':
    mcp.run(transport='stdio')
