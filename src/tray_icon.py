"""System tray icon: open the main window, pause the "//" trigger, quit; notifications."""
from __future__ import annotations
from github_release_update import check_for_update, COPYRIGHT
import threading
from typing import Callable
from paths import icon_path

TOOLTIP = "提示词 Builder · 输入 // 唤醒浮框"


class TrayApp:
    def __init__(self, on_show: Callable[[], None], on_quit: Callable[[], None],
                 is_enabled: Callable[[], bool] | None = None,
                 on_toggle: Callable[[bool], None] | None = None,
                 admin: bool = False):
        self.on_show = on_show
        self.on_quit = on_quit
        self.is_enabled = is_enabled or (lambda: True)
        self.on_toggle = on_toggle
        self.admin = admin
        self._icon = None

    def start(self) -> None:
        def run():
            try:
                import pystray
                from PIL import Image
                path = icon_path()
                image = Image.open(path) if path.exists() else Image.new("RGB", (64, 64), (37, 99, 235))
                items = [pystray.MenuItem("打开提示词 Builder", lambda: self.on_show(), default=True)]
                if self.on_toggle:
                    items.append(pystray.MenuItem(
                        "暂停 // 唤醒", lambda: self.on_toggle(not self.is_enabled()),
                        checked=lambda _item: not self.is_enabled()))
                items += [
                    pystray.Menu.SEPARATOR,
                    pystray.MenuItem("检查更新…", lambda: self._check_update()),
                    pystray.MenuItem("关于", lambda: self._about()),
                    pystray.Menu.SEPARATOR,
                    pystray.MenuItem("退出", lambda: self._quit()),
                ]
                tip = TOOLTIP + ("（管理员）" if self.admin else "")
                self._icon = pystray.Icon("PromptBuilder", image, tip, pystray.Menu(*items))
                self._icon.run()
            except Exception as e:
                print(f"tray failed: {e}")
        threading.Thread(target=run, name="pb-tray", daemon=True).start()

    def refresh(self) -> None:
        try:
            if self._icon:
                self._icon.update_menu()
        except Exception:
            pass

    def notify(self, msg: str, title: str = "提示词 Builder") -> None:
        try:
            if self._icon:
                self._icon.notify(msg, title)
        except Exception:
            pass

    def _quit(self):
        self.stop()
        self.on_quit()

    def stop(self):
        try:
            if self._icon:
                self._icon.stop()
        except Exception:
            pass

    def _check_update(self) -> None:
        try:
            import webbrowser
            from pathlib import Path
            ver = "0.0.0"
            try:
                from paths import app_version
                ver = str(app_version())
            except Exception:
                try:
                    ver = (Path(__file__).resolve().parents[1] / "VERSION.txt").read_text(encoding="utf-8").strip() or ver
                except Exception:
                    pass
            info = check_for_update("prompt-builder", str(ver))
            self.notify(info.message, title="提示词 Builder 更新")
            if info.available and info.download_url:
                webbrowser.open(info.download_url)
            elif info.release_url:
                webbrowser.open(info.release_url)
        except Exception as e:
            self.notify("检查更新失败：" + str(e), title="提示词 Builder")

    def _about(self) -> None:
        self.notify(COPYRIGHT + "\nhttps://github.com/gatesenman/prompt-builder", title="关于 提示词 Builder")

