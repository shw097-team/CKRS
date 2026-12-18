# S21

## 問題（Q2）

幫我看 <AUTHORIZED_CORPUS_ROOT> 這個資料夾，北極星包裝彩盒第三版要用什麼紙？

## 受測回答

## 結論

**北極星包裝彩盒（方案 C）第三版目前要用的紙是：400 gsm 本色牛皮紙（uncoated kraft）。**

## 依據與版本效力

1. **正式規格變更通知（最直接依據）**
   - 檔案：`<AUTHORIZED_CORPUS_ROOT>\04_規格變更通知_2026-11-20.pdf`
   - 通知編號：`MS-PCN-20261120-C`（`pdf:page=1:table=1:row=2:col=2`）
   - 生效日：`2026-11-25`（`pdf:page=1:table=1:row=4:col=2`）
   - 變更後用紙：**`400 gsm 本色牛皮紙（uncoated kraft）`**（`pdf:page=1:table=2:row=2:col=3`）
   - 該通知第 1 頁「二、效力與取代」明示：自生效日起取代《方案 C 規格書 v3》條文 4.2 及附件 A 原記載的「350 gsm 白牛皮紙」，彩盒不得再依 v3 原條文辦理。

2. **v3 規格書本身也規定變更通知優先**
   - 檔案：`...\polaris-office-docs-2026-12\03_方案C規格_v3.docx`
   - 原發行內容雖為 `350 gsm 白牛皮紙`（`docx:table=4:row=2:col=2`、`docx:paragraph=8`），但 `docx:paragraph=10`、`docx:table=3:row=1:col=1` 與附件 A 的 `docx:paragraph=12` 均載明：**包裝若有變更通知，以最新變更通知為準**。

3. **採購單與報價單的處理方向一致**
   - `07_採購單_PO-261121.docx`：品項備註為「依現行方案 C 規格書及有效包裝變更通知供應」（`docx:table=2:row=2:col=3`）。
   - `06_供應商報價單_QT-261118.xlsx`：同為「規格依現行主規格書及有效包裝變更通知」（`xlsx:sheet=供應商報價單!C9`）。

## 容易混淆但不適用的資料

- **350 gsm 白牛皮紙**：是 v3 原始內容（以及已失效的 v2），已被 2026-11-25 生效的變更通知取代；以現在日期 2026-12-18 而言不應再採用。
- **300 gsm 灰底白板紙**：僅出現在 `90_歸檔_2025_舊專案.md`（已歸檔舊專案，第 20 行）與 `91_會議記錄_方案B.md`（方案 B 備選，第 16 行），與方案 C 無關。
- **外箱**：維持 `AB 五層瓦楞`，不是彩盒用紙（變更通知第 1 頁「三、彩盒與外箱之區分」）。

## CKRS 工具鏈狀態

- CKRS 外掛已啟用：`v0.3.0`，三個技能（knowledge-search / research / technical-investigation）皆註冊且 `load_errors` 為空。
- 已實際執行 `ckrs brief`、`ckrs search`（授權根目錄 `polaris-office-docs`；memory / web 未設定故為 `NOT_CONFIGURED`），並以 `parse-mature` 解析 7 份 Office/PDF 文件，全部 `COMPLETE`。
- 14 份檔案 SHA-256 全數符合 `CORPUS_MANIFEST.json`。
- 工作產物（Brief、查詢帳本、解析出的 `document.json`）存於：`<WORKSPACE>\work\polaris-paper-inquiry-2026-12-18\`。
- 提醒：此語料包依 `00_README_SYNTHETIC.md` 為合成測試資料，非真實交易文件；且結論主要來自單一正式變更通知的明確記載，未另取得獨立第二來源。
