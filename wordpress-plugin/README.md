# Reelvend WordPress / WooCommerce 连接器插件

免费连接器插件：让 WooCommerce 商家在后台选中商品 → 一键调用 Reelvend API 出多语种带货视频。
真正的生成与计费都在 Reelvend SaaS，本插件只是客户端。

## 目录
```
reelvend/
├── reelvend.php                      # 主文件（插件头 + 加载）
├── readme.txt                        # WordPress.org 提交用（含外部服务披露）
├── uninstall.php                     # 卸载清理 options
├── assets/reelvend-admin.js          # 后台按钮交互
└── includes/
    ├── class-reelvend-client.php     # Reelvend API 客户端（wp_remote_post）
    └── class-reelvend-admin.php      # 设置页 + 商品出片按钮 + admin-ajax
```

## 商家使用流程
1. 安装并激活插件。
2. 设置 → Reelvend：填 API base、API token（在 reelvend.com 账户获取）、目标市场、语言。
3. 编辑任意商品 → 右侧「Reelvend video」框 → 点「Generate with Reelvend」。
4. 拿到多语种 / 多比例视频链接。

调用的后端端点：`POST /api/v1/integrations/quick_generate`（见 ../openapi 同款逻辑，已在主站实现并测试）。

## 打包成可安装 zip
```bash
cd wordpress-plugin && zip -r reelvend.zip reelvend
```
商家在 WordPress 后台「插件 → 安装插件 → 上传插件」选该 zip 即可。

## 分发三条路（详见根目录对话结论）
1. 自托管：把 reelvend.zip 放官网下载（零审核，最快）。
2. WordPress.org 插件库：免费、流量大；人工审核 ≤14 工作日；GPL、安全、**已在 readme.txt 披露外部服务**。
3. WooCommerce 市场：**不建议**——70/30 分成且禁止站外引导付费，与「连外部 SaaS」模式冲突。

## 合规要点（已内置）
- GPLv2+；所有输出转义（esc_html/esc_attr/esc_url）；输入 sanitize。
- admin-ajax 带 nonce + `current_user_can('edit_products')` 权限校验。
- readme.txt 明确披露发往 Reelvend 的数据与 TOS/隐私链接。
- token 由商家自行填入，不硬编码、不内置密钥。
