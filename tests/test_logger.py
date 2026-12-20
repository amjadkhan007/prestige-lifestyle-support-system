from prestige_support.logger import setup_logging


def test_setup_logging_creates_log_file(tmp_path, monkeypatch):
    import prestige_support.logger as logger_module

    # Use a temporary directory instead of the actual project logs directory
    monkeypatch.setattr(logger_module, "LOGS_DIR", tmp_path / "logs")

    logger = setup_logging()
    logger.info("Automated logging test")

    # Ensure log messages are written to the file
    for handler in logger.handlers:
        handler.flush()

    log_file = tmp_path / "logs" / "application.log"

    assert log_file.exists()
    assert "Automated logging test" in log_file.read_text(encoding="utf-8")