
from prestige_support.logger import setup_logging
from prestige_support.workflow import run_workflow


def main():
    logger = setup_logging()

    print("=" * 55)
    print("Prestige Lifestyle Support System")
    print("=" * 55)

    logger.info("Application started")

    try:
        run_workflow(logger)
    except KeyboardInterrupt:
        print("\nWorkflow interrupted by user.")
        logger.warning("Workflow interrupted by user")
    except Exception:
        print("\nAn unexpected error occurred. Check the application log.")
        logger.exception("Unexpected application error")

    print("\nApplication finished.")


if __name__ == "__main__":
    main()
