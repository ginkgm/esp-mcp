"""
Utility functions for ESP-IDF tools
"""
import os
import asyncio
from typing import Tuple, Callable, Optional


async def run_command_async(
    command: str,
    timeout: int = None,
    log_file: str = None,
    on_stdout_line: Optional[Callable[[str], None]] = None,
    on_stderr_line: Optional[Callable[[str], None]] = None
) -> Tuple[int, str, str]:
    """Run a command asynchronously and capture output

    Args:
        command: The command to run
        timeout: Optional timeout in seconds. If None, no timeout is applied.
        log_file: Optional path to log file for real-time output. If provided, output will be written in real-time.
        on_stdout_line: Optional callback function called for each stdout line in real-time.
                       Function signature: async def callback(line: str) -> None
        on_stderr_line: Optional callback function called for each stderr line in real-time.
                       Function signature: async def callback(line: str) -> None

    Returns:
        Tuple[int, str, str]: Return code, stdout, stderr
    """
    process = None
    log_file_handle = None

    async def _run_with_logging():
        nonlocal process, log_file_handle
        try:
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout_lines = []
            stderr_lines = []

            if log_file:
                log_file_handle = open(log_file, 'w', encoding='utf-8')

            async def read_stream(stream, lines_list, callback=None, is_stderr=False):
                """Read stream line by line and optionally write to log file and call callback"""
                while True:
                    line = await stream.readline()
                    if not line:
                        break
                    decoded_line = line.decode('utf-8', errors='replace')
                    lines_list.append(decoded_line)

                    # Write to log file
                    if log_file_handle:
                        log_file_handle.write(decoded_line)
                        log_file_handle.flush()

                    # Call real-time callback if provided
                    if callback:
                        try:
                            if asyncio.iscoroutinefunction(callback):
                                await callback(decoded_line)
                            else:
                                callback(decoded_line)
                        except Exception as e:
                            # Don't let callback errors break the command execution
                            pass

            # Read stdout and stderr concurrently
            await asyncio.gather(
                read_stream(process.stdout, stdout_lines, on_stdout_line, is_stderr=False),
                read_stream(process.stderr, stderr_lines, on_stderr_line, is_stderr=True)
            )

            await process.wait()
            stdout = ''.join(stdout_lines)
            stderr = ''.join(stderr_lines)
            return process.returncode, stdout, stderr
        except Exception as e:
            return 1, "", f"Error executing command: {str(e)}"

    try:
        if timeout:
            try:
                return await asyncio.wait_for(_run_with_logging(), timeout=timeout)
            except asyncio.TimeoutError:
                # Terminate the process if it's still running
                if process and process.returncode is None:
                    try:
                        process.terminate()
                        # Wait a bit for graceful termination
                        try:
                            await asyncio.wait_for(process.wait(), timeout=5)
                        except asyncio.TimeoutError:
                            # Force kill if still running
                            process.kill()
                            await process.wait()
                    except Exception:
                        pass
                if log_file_handle:
                    log_file_handle.write(f"\n[Command timed out after {timeout} seconds]\n")
                    log_file_handle.flush()
                return 124, "", f"Command timed out after {timeout} seconds"
        else:
            return await _run_with_logging()
    finally:
        if log_file_handle:
            log_file_handle.close()

def get_esp_idf_dir(idf_path: str = None) -> str:
    """Get the ESP-IDF directory path

    Args:
        idf_path: Optional path to ESP-IDF directory. If None or empty, uses IDF_PATH environment variable.

    Returns:
        str: Path to the ESP-IDF directory

    Raises:
        ValueError: If idf_path is not provided and IDF_PATH environment variable is not set
    """
    if idf_path:
        return idf_path
    if "IDF_PATH" in os.environ:
        return os.environ["IDF_PATH"]
    raise ValueError("IDF_PATH must be provided either as parameter or environment variable")

def get_export_script(idf_path: str = None) -> str:
    """Get the path to the ESP-IDF export script

    Args:
        idf_path: Optional path to ESP-IDF directory. If None or empty, uses IDF_PATH environment variable.

    Returns:
        str: Path to the export script
    """
    return os.path.join(get_esp_idf_dir(idf_path), "export.sh")

def check_esp_idf_installed(idf_path: str = None) -> bool:
    """Check if ESP-IDF is installed

    Args:
        idf_path: Optional path to ESP-IDF directory. If None or empty, uses IDF_PATH environment variable.

    Returns:
        bool: True if ESP-IDF is installed, False otherwise
    """
    try:
        return os.path.exists(get_esp_idf_dir(idf_path))
    except ValueError:
        return False

async def list_serial_ports() -> Tuple[int, str, str]:
    """List available serial ports for ESP devices

    Returns:
        Tuple[int, str, str]: Return code, stdout with port list, stderr
    """
    try:
        # Try to use idf.py to list ports (if available)
        process = await asyncio.create_subprocess_shell(
            "python -m serial.tools.list_ports",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        return process.returncode, stdout.decode(), stderr.decode()
    except Exception as e:
        # Fallback: try common port patterns
        common_ports = ["/dev/ttyUSB0", "/dev/ttyUSB1", "/dev/ttyACM0", "/dev/ttyACM1",
                       "/dev/cu.usbserial-*", "/dev/cu.SLAB_USBtoUART", "COM1", "COM2", "COM3"]
        port_info = "Common ESP device ports to try:\n" + "\n".join(common_ports)
        return 0, port_info, f"Note: Could not auto-detect ports. Error: {str(e)}"
