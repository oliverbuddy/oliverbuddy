<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark) and (max-width: 600px)" srcset="assets/cover-mobile-dark.svg">
    <source media="(prefers-color-scheme: light) and (max-width: 600px)" srcset="assets/cover-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="assets/cover-desktop-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/cover-desktop-light.svg">
    <img src="assets/cover-desktop-light.svg" alt="小记 · 公开版：写了十年，从界面到服务端。我是 Oliver，一名做了十年软件的工程师，目前独立开发小记；近期计划：Android 端已完成，WebDAV 备份与 iOS 端在推进。" width="100%">
  </picture>
</p>

## 关于

我是 Oliver，独立开发者，做了十年软件。早期从客户端界面做起，之后逐步承担服务端、数据与自动化，现在独立负责产品的完整链路：交互与实现、接口、构建到发布。

目前主要在做「小记」——一款本地优先的 Android Markdown 笔记应用，使用 Flutter / Dart 开发。此前也维护过本地加密工具与行情桌面组件，习惯把一件事从头做完整。

- **目前在做**：小记的 Android 端，以及备份、加密与发布流程
- **技术侧重**：移动端应用、服务端接口、本地加密、桌面组件与自动化
- **正在学习**：Kubernetes、WebDAV 增量备份
- **可交流方向**：Flutter、本地优先与隐私设计、Markdown、中文效率工具
- **一贯坚持**：做小而完整、能够长期使用的工具

## 作品

<!-- PROJECTS:START -->
### 01 · [private_notes](https://github.com/oliverbuddy/private_notes) · 小记

本地优先的 Android Markdown 笔记应用。不设账号、不请求网络、不做云端同步，所有内容以 `.md` 文件保存在设备本地。

- **零层级编辑**：不设标题、分类与目录，打开即可输入，内容自动保存。
- **纯文件存储**：每篇笔记对应一个 Markdown 文件，按年月归档，可直接导出、迁移或用其他工具打开。
- **默认安全**：支持应用锁、单篇 AES-256-GCM 加密与截屏保护；正式版不申请网络权限。
- **聚焦单一平台**：目前只做 Android，优先把写作体验和细节做扎实。

<sub>后续计划：WebDAV 增量备份（飞牛 NAS）、iOS 端与签名发布，以及加密笔记的附件加密。</sub>

<img src="assets/pills/flutter.svg" alt="Flutter" height="24"> <img src="assets/pills/dart.svg" alt="Dart" height="24"> <img src="assets/pills/android.svg" alt="Android" height="24"> · 更新于 2026.12

[下载最新版 →](https://github.com/oliverbuddy/private_notes/releases/latest) · [官网](https://oliverbuddy.github.io/private_notes/)

<sub>公开仓库每日由 GitHub API 同步 · <a href="https://github.com/oliverbuddy/oliverbuddy/blob/main/scripts/profile_config.json">筛选规则</a> · <a href="https://github.com/oliverbuddy?tab=repositories">全部仓库 →</a></sub>
<!-- PROJECTS:END -->

> 宁可多留一份，也不要让任何一篇笔记消失。

**其他作品**

- **lock_box** — 本地加密工具，只负责加解密，不存储任何用户数据。
- **binance_widget_assistant** — Android 桌面组件，用于在桌面实时查看币安行情。

## 技术栈

技术选型服从于具体问题，以下是目前日常使用的工具。

**客户端**　<img src="assets/pills/flutter.svg" alt="Flutter" height="24"> <img src="assets/pills/dart.svg" alt="Dart" height="24"> <img src="assets/pills/cpp.svg" alt="C++" height="24"> <img src="assets/pills/javascript.svg" alt="JavaScript" height="24"><br>　　　　<sub>移动端与桌面应用的界面、交互及本地存储</sub>

**服务端**　<img src="assets/pills/python.svg" alt="Python" height="24"><br>　　　　<sub>接口、数据处理与自动化脚本</sub>

**工程**　<img src="assets/pills/git.svg" alt="Git" height="24"> <img src="assets/pills/github-actions.svg" alt="GitHub Actions" height="24"> <img src="assets/pills/docker.svg" alt="Docker" height="24"><br>　　　　<sub>版本管理、持续集成与部署</sub>

**在学**　<img src="assets/pills/kubernetes.svg" alt="Kubernetes" height="24"><br>　　　　<sub>尚未达到熟练程度</sub>

## 工作方式

- **先界定问题，再选择工具。** 语言与框架放在最后决定；动手前先写清问题、边界与取舍。
- **数据能留在本地，就不经过服务器。** 一个人能维护好的系统，不拆成多个服务。
- **按「半年后还要重读」的标准写代码。** 命名、提交说明与文档，要让别人和未来的自己都能看懂。

## 数据与贡献

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark) and (max-width: 600px)" srcset="assets/stats-mobile-dark.svg">
    <source media="(prefers-color-scheme: light) and (max-width: 600px)" srcset="assets/stats-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="assets/stats-desktop-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/stats-desktop-light.svg">
    <img src="assets/stats-desktop-light.svg" alt="GitHub 数据：公开仓库、关注者、累计 Star 与最近更新" width="100%">
  </picture>
</p>

<!-- STATS:START -->
<sub>01 个公开仓库 · 07 位关注者 · 00 Star · 更新于 2026.12.14。每日 11:17 自动同步，不含本主页。</sub>
<!-- STATS:END -->

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/oliverbuddy/oliverbuddy/output/github-contribution-grid-snake-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/oliverbuddy/oliverbuddy/output/github-contribution-grid-snake.svg">
    <img src="https://raw.githubusercontent.com/oliverbuddy/oliverbuddy/output/github-contribution-grid-snake.svg" alt="近一年 GitHub 贡献热力图动画" width="100%">
  </picture>
</p>

## 联系

- **邮箱**：[qiwei0727@163.com](mailto:qiwei0727@163.com)
- **小记**：[官网](https://oliverbuddy.github.io/private_notes/) · [下载最新版](https://github.com/oliverbuddy/private_notes/releases/latest) · [问题反馈](https://github.com/oliverbuddy/private_notes/issues)
- **GitHub**：[@oliverbuddy](https://github.com/oliverbuddy) · [全部仓库](https://github.com/oliverbuddy?tab=repositories)

技术、工具或合作相关的事，欢迎邮件联系。

---

<sub>封面、数据卡与技术标签均为手写 SVG，配色取自 <a href="https://github.com/oliverbuddy/private_notes">小记</a>；项目与数据每日 11:17 由 GitHub Actions 自动同步，贡献图来自 <a href="https://github.com/oliverbuddy/oliverbuddy/tree/output">output</a> 分支。</sub>
