import os, sys, asyncio
from utils.args_parser import Args


async def set_root():
    root = os.path.dirname(os.path.abspath(__file__))
    sys.path.append(root)
    os.chdir(root)


async def main():
    await set_root()
    args = Args()

    if args.setup:
        from utils.setup import SetUp

        su = SetUp()
        await su.envire()
        su.libs()

        from utils.model_downloader import ModelDownloader, YoloModelPack
        pack = YoloModelPack(size="n")
        downloader = ModelDownloader("models", overwrite=False)
        downloader.download_many(pack.all())

    if args.ui:
        from app.ui.main_window import run_ui
        run_ui()
        return


if __name__ in {"__main__", "__mp_main__"}:
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("KeyboardInterrupt received. Exiting.")
