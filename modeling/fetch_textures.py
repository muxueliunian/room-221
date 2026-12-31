"""可选：在自己电脑上下载几张 CC0 扫描贴图，替换程序生成的表面细节。
用法：python modeling/fetch_textures.py
来源 ambientCG（https://ambientcg.com），许可 CC0 1.0。存到 modeling/.textures/（不进仓库），来源记录在同目录 SOURCES.md。
下载失败的那几项继续用程序生成的，不影响渲染。想恢复原样，删掉 modeling/.textures/ 即可。"""
import datetime
import hashlib
import io
import json
import os
import sys
import urllib.request
import zipfile
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, ".textures")
# 替换哪张细节图 -> (素材编号, 取哪种图, 平铺一遍对应多少米, 用在哪里)
LIST = {
    "n_weave": ("Fabric030", "NormalGL", .30, "被子、窗帘、床单等平纹布"),
    "n_plaster": ("PaintedPlaster003", "NormalGL", 1.6, "墙面、天花"),
    "n_powder": ("PaintedMetal004", "NormalGL", .60, "铁架、金属框"),
    "smudge": ("Fingerprints001", "Rough", .80, "各种表面的手印和油渍（粗糙度）"),
}
LIMIT = 80 * 1024 * 1024


def fetch(asset):
    url = f"https://ambientcg.com/get?file={asset}_1K-JPG.zip"
    req = urllib.request.Request(url, headers={"User-Agent": "texture-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("文件过大，已放弃")
    return url, data


def pick(data, kind):
    """压缩包只在内存里读，只取图片，不往磁盘解压别的东西"""
    z = zipfile.ZipFile(io.BytesIO(data))
    names = [n for n in z.namelist() if n.lower().endswith((".jpg", ".png")) and z.getinfo(n).file_size < LIMIT]
    for k in ([kind] if kind != "Rough" else ["Roughness", "Opacity", "Color"]):
        for n in names:
            if k.lower() in n.lower():
                return n, Image.open(io.BytesIO(z.read(n))).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    raise ValueError(f"压缩包里没有 {kind} 图：{names}")


def main():
    os.makedirs(OUT, exist_ok=True)
    scale, log, bad = {}, [], 0
    for name, (asset, kind, size, use) in LIST.items():
        try:
            url, data = fetch(asset)
            member, im = pick(data, kind)
            if kind == "Rough":                 # 统一到平均 0.86，只保留起伏
                g = np.asarray(im.convert("L"), "f4") / 255
                g = np.clip(.86 + (g - g.mean()) * .8, .35, 1)
                im = Image.fromarray((g * 255).astype("uint8")).convert("RGB")
            im.save(os.path.join(OUT, name + ".png"))
            scale[name] = size
            log.append(f"| {name}.png | {asset}（{member}） | {url} | CC0 1.0 | {use} | {datetime.date.today()} | {hashlib.sha256(data).hexdigest()} |")
            print(f"已下载 {asset} -> {name}.png（{use}）")
        except Exception as e:                  # 网络、编号变动、格式变动都不该中断
            bad += 1
            print(f"跳过 {asset}：{e}。{use}继续用程序生成的贴图")
    json.dump(scale, open(os.path.join(OUT, "scale.json"), "w"), indent=1)
    if log:
        with open(os.path.join(OUT, "SOURCES.md"), "w", encoding="utf-8") as f:
            f.write("# 扫描贴图来源\n\n| 文件 | 素材 | 下载地址 | 许可 | 用途 | 日期 | 压缩包 SHA-256 |\n| --- | --- | --- | --- | --- | --- | --- |\n" + "\n".join(log) + "\n")
    print(f"完成：{len(log)} 张可用，{bad} 张跳过。接着正常运行 render.py 或 build.py 即可。")
    return 0 if log else 1


if __name__ == "__main__":
    sys.exit(main())
