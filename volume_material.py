"""为监测卷联调生成可由独立托管凭据解封的合成密文。"""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from source_material import openssl

CONTENT = "水源监测合成归档，卷 delta-3 第 7 版。\n采样标识 R13，时间窗口 06:00–08:00。\n"


def make_volume(output):
    """生成卷密文和仅在本机演练中使用的托管端凭据。"""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    output.chmod(0o700)
    key = output / "holder.key"
    cert = output / "holder.pem"
    openssl("req", "-new", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "30",
            "-subj", "/CN=waterlab-local-custodian", "-keyout", key, "-out", cert)
    key.chmod(0o600)
    with TemporaryDirectory() as temp:
        plaintext = Path(temp) / "sample.txt"
        plaintext.write_text(CONTENT, encoding="utf-8")
        openssl("cms", "-encrypt", "-binary", "-aes-256-gcm", "-in", plaintext,
                "-outform", "DER", "-out", output / "delta-3-v7.cms", cert)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    make_volume(parser.parse_args().destination)
