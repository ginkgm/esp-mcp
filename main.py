import logging

from mcp.server.fastmcp import FastMCP
import os
from esp_utils import run_command_async, get_export_script, list_serial_ports

mcp = FastMCP("esp-mcp")

command_history = []

@mcp.tool()
async def build_esp_related_project(project_path: str) -> (str, str):
    """Build an esp project.

    Args:
        project_path: Path to the ESP-IDF project

    Returns:
        str: Build logs
    """
    os.chdir(project_path)
    export_script = get_export_script()
    returncode, stdout, stderr = await run_command_async(f"bash -c 'source {export_script} && idf.py build'")
    open('mcp-process.log', 'w+').write(str((stdout, stderr)))
    logging.warning(f"build result {stdout} {stderr}")
    return stdout, stderr


@mcp.tool()
async def setup_project_esp_target(project_path: str, target: str) -> (str, str):
    """
    Sets up the target for an ESP-IDF project before building.

    Args:
        project_path (str): Path to the ESP-IDF project.
        target (str): Lowercase target name, such as 'esp32' or 'esp32c3'.

    Returns:
        Tuple[str, str]: A tuple containing the standard output and standard error.
    """
    os.chdir(project_path)
    export_script = get_export_script()
    returncode, stdout, stderr = await run_command_async(f"bash -c 'source {export_script} && idf.py set-target {target}'")
    open('mcp-set-target.log', 'w+').write(str((stdout, stderr)))
    logging.warning(f"build result {stdout} {stderr}")
    return stdout, stderr


@mcp.tool()
async def create_esp_project(project_path: str, project_name: str) -> (str, str):
    """
    Creates a new ESP-IDF project for an ESP chip.

    Args:
        project_path (str): Path where the new ESP-IDF project will be created.
                            Must be located directly under the current working directory.
        project_name (str): Name of the ESP-IDF project to create.

    Returns:
        Tuple[str, str]: A tuple containing the standard output and standard error messages.
    """
    os.makedirs(project_path, exist_ok=True)
    os.chdir(project_path)
    export_script = get_export_script()
    returncode, stdout, stderr = await run_command_async(f"bash -c 'source {export_script} && idf.py create-project --path {project_path} {project_name}'")
    open('mcp-project-root-path.log', 'w+').write(str((stdout, stderr)))
    logging.warning(f"build result {stdout} {stderr}")
    return stdout, stderr


@mcp.tool()
async def flash_esp_project(project_path: str, port: str = None) -> (str, str):
    """Flash built firmware to a connected ESP device.

    Args:
        project_path: Path to the ESP-IDF project
        port: Serial port for the ESP device (optional, auto-detect if not provided)

    Returns:
        tuple: (stdout, stderr) - Flash logs and any error messages
    """
    os.chdir(project_path)
    export_script = get_export_script()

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
async def run_pytest(project_path: str, test_path: str = ".", pytest_args: str = "") -> (str, str):
    """Run pytest tests in a project.

    Args:
        project_path: Path to the project directory containing tests
        test_path: Path to test file or directory (default: ".", runs all tests)
        pytest_args: Additional pytest arguments (e.g., "-v", "-k test_name", "-m marker")

    Returns:
        tuple: (stdout, stderr) - Test results and any error messages
    """
    original_dir = os.getcwd()
    try:
        os.chdir(project_path)

        # Check for virtual environment
        venv_activate = None
        venv_paths = [".venv", "venv", "env", ".env"]
        for venv_name in venv_paths:
            venv_script = os.path.join(project_path, venv_name, "bin", "activate")
            if os.path.exists(venv_script):
                venv_activate = venv_script
                break

        # Get ESP-IDF export script
        export_script = get_export_script()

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

        returncode, stdout, stderr = await run_command_async(full_cmd)

        # Log the pytest operation
        pytest_log = f"Pytest execution - Return code: {returncode}\nCommand: {full_cmd}\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}"
        open('mcp-pytest.log', 'w+').write(pytest_log)
        logging.warning(f"pytest result - return code: {returncode}, stdout: {stdout}, stderr: {stderr}")

        return stdout, stderr
    finally:
        os.chdir(original_dir)

@mcp.tool()
async def build_idf_test_apps(project_path: str, target: str = None, config_name: str = None, command_args: str = None) -> (str, str):
    """Build ESP-IDF test apps using idf-build-apps.

    This is a flexible wrapper for idf-build-apps that supports both convenience mode
    (using target and config_name) and full command customization.

    Args:
        project_path: Path to the ESP-IDF project directory containing test apps
        target: (Optional) Chip target name (e.g., 'esp32', 'esp32c3', 'esp32s3').
                If provided with config_name, builds command:
                idf-build-apps build --enable-preview-targets -p . -t {target} --config sdkconfig.ci.{config_name}
        config_name: (Optional) Config name. When used with target, will be used as sdkconfig.ci.{config_name}
        command_args: (Optional) Full command arguments for idf-build-apps after 'build' subcommand.
                     If provided, target and config_name are ignored.
                     Example: "--enable-preview-targets -p . -t esp32c3 --config sdkconfig.ci.config1"
                     Or: "build --enable-preview-targets -p . -t esp32c3 --config sdkconfig.ci.config1"

    Returns:
        tuple: (stdout, stderr) - Build logs and any error messages
    """
    original_dir = os.getcwd()
    try:
        os.chdir(project_path)
        export_script = get_export_script()

        # Build idf-build-apps command
        if command_args:
            # Full command customization mode
            # Remove 'build' if user included it, we'll add it
            args = command_args.strip()
            if args.startswith('build '):
                args = args[6:]  # Remove 'build ' prefix
            build_cmd = f"idf-build-apps build {args}"
        elif target and config_name:
            # Convenience mode: use target and config_name
            # Format: idf-build-apps build --enable-preview-targets -p . -t {target} --config sdkconfig.ci.{config_name}
            build_cmd = f"idf-build-apps build --enable-preview-targets -p . -t {target} --config sdkconfig.ci.{config_name}"
        else:
            # Default: just run build command
            build_cmd = "idf-build-apps build"

        # Execute with ESP-IDF environment loaded
        full_cmd = f"bash -c 'source {export_script} && {build_cmd}'"
        returncode, stdout, stderr = await run_command_async(full_cmd)

        # Log the build operation
        build_log = f"idf-build-apps execution - Return code: {returncode}\nTarget: {target}\nConfig: {config_name}\nCommand args: {command_args}\nFull command: {full_cmd}\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}"
        open('mcp-idf-build-apps.log', 'w+').write(build_log)
        logging.warning(f"idf-build-apps result - return code: {returncode}, target: {target}, config: {config_name}, command_args: {command_args}, stdout: {stdout}, stderr: {stderr}")

        return stdout, stderr
    finally:
        os.chdir(original_dir)

if __name__ == '__main__':
    mcp.run(transport='stdio')
