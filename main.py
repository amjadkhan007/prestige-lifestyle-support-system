from prestige_support.logger import setup_logging


def main():
    logger = setup_logging()

    print("Prestige Lifestyle Support System")
    print("Application starting...")

    logger.info("Application started successfully")


if __name__ == "__main__":
    main()