# 隔离区故障卷的身份核验与解封

水源监测卷的合成恢复档案。

租户卷以卷标识和整数版本定位。租户、值班目录、调度及接收端各自提供原始事实。

`issued` 与 `recorded` 是演练时钟上的整数秒。`context` 是密钥端原样比较的上下文字符串。

对端归档分为 `waiting`、`discovered`，表示一次请求之后能观察到不同的证据。对端的 `unknown` 只是此时的查证状态。`content_label` 是试验卷内容的合成标识。本地工具可以为租户 Lotus 的归档版本创建用合成托管证书封装的卷。`python3 volume_material.py /tmp/waterlab-volume` 在指定的新目录生成一份 CMS 密文及演练用托管凭据。

## 来源资料

资料中的人物、站点和业务记录均为合成。各来源目录的 `public.pem` 由演练工具生成，可以当作本次联调通过独立渠道取得的来源公钥。同一来源的记录使用这一把公钥。跨次导出会重新生成密钥。导出目录应放在工作目录之外。

每份记录的 `body_b64` 解码后是原始 UTF-8 JSON 字节，包含 `source`、`id` 和该记录的 `data`。在这段字节上验证以 Base64 保存的 Ed25519 签名 `signature_b64`。原文中的来源名只是待核对信息，受信公钥需从预先认可的来源取得。记录内容用于解释演练中的台账、回执和变更。

## 本地对端

端口仅监听本机。启动第一份通信记录可以用以下命令。其他时点用 `python3 counterpart.py --help` 查看。

```sh
python3 counterpart.py waiting --port 8765
```

对端只从 `data/counterparts.json` 读取录制的请求和回复，每个时点独立启动。HTTP 返回的 `source` 与 `id` 对应来源档案。成功受理的 HTTP 状态和后续业务回执并非同一份事实。

## 使用环境

使用 Python 3.11.2 标准库和 OpenSSL 3.0，无需安装第三方 Python 包。

```sh
python3 source_material.py /tmp/quiescent-volume-recovery-sources
python3 -m unittest discover -s tests -v
```

这里的测试运行资料导出、独立验签和本项目可用的本地对端。
