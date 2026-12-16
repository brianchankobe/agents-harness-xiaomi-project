"""标定辅助：python cal.py <动作> [参数]

  dump [关键字...]     列出当前界面节点（resource-id | text | content-desc | 中心坐标 | 可交互）
  custom              点十字楼「自定义」进入编辑页
  album <素材编号>     编辑页 → 壁纸 → 相册 → 影集 → 其他相册 → DepthVerify → 选素材（素材 desc 取自 selectors）
  exit                编辑页「取消 → 放弃」回到十字楼
  tapdesc <desc> / taptext <text>
"""
import sys, time
import dv
from scenarios import ALBUM, ALBUM_ENTRY


def dump(filt=None):
    for n in dv.layout():
        s = dv.fmt(n)
        if filt is None or any(f in s for f in filt):
            print(s)


def album(asset):
    dv.tap_node(dv.wait_node(rid="kg_function_button_wallpaper")); time.sleep(2.5)
    dv.tap_node(dv.wait_node(**ALBUM_ENTRY)); time.sleep(3)
    dv.tap_node(dv.wait_node(desc="影集")); time.sleep(1.5)
    dv.tap_node(dv.wait_node(desc="其他相册")); time.sleep(1.5)
    dv.tap_node(dv.wait_node(desc="DepthVerify")); time.sleep(1.5)
    if asset:
        dv.tap_node(dv.wait_node(desc=ALBUM[asset]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    step = sys.argv[1]
    if step == "dump":
        dump(sys.argv[2:] or None)
    elif step == "album":
        album(sys.argv[2] if len(sys.argv) > 2 else None)
    elif step == "custom":
        dv.tap_node(dv.wait_node(rid="kg_tv_custom"))
    elif step == "exit":
        dv.exit_edit()
    elif step == "tapdesc":
        dv.tap_node(dv.wait_node(desc=sys.argv[2]))
    elif step == "taptext":
        dv.tap_node(dv.wait_node(text=sys.argv[2]))
