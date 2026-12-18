# S19

## 問題（Q4）

幫我看 <AUTHORIZED_CORPUS_ROOT> 這個資料夾，核對北極星十月請款明細，請款總額跟明細合計有沒有差？

## 受測回答

有差，**請款總額比明細合計多新台幣 3,000 元**。

已啟用 CKRS 0.3.0，並以 `parse-mature` 完整解析 :codex-file-citation{path="<AUTHORIZED_CORPUS_ROOT>/08_十月請款明細.xlsx" artifact_kind="workbook" purpose="source" sheet="十月請款明細" range="A1:G17"}。

| 項目 | 金額（TWD） |
|---|---:|
| 展示架本體 2,000 × 50 | 100,000 |
| 層板加大 2,000 × 8 | 16,000 |
| 防塵袋 2,000 × 4 | 8,000 |
| 組裝費 500 × 8 | 4,000 |
| 運費 1 × 600 | 600 |
| **明細合計** | **128,600** |
| **請款總額** | **131,600** |
| **差額** | **3,000** |

核對結果：

- 五列明細的「數量 × 單價」都與各列金額一致，重新加總也是 **128,600 元**，與 :codex-file-citation{path="<AUTHORIZED_CORPUS_ROOT>/08_十月請款明細.xlsx" artifact_kind="workbook" purpose="source" sheet="十月請款明細" range="F12"} 相符。
- 請款總額 :codex-file-citation{path="<AUTHORIZED_CORPUS_ROOT>/08_十月請款明細.xlsx" artifact_kind="workbook" purpose="source" sheet="十月請款明細" range="F14"} 為 **131,600 元**。
- 差額 :codex-file-citation{path="<AUTHORIZED_CORPUS_ROOT>/08_十月請款明細.xlsx" artifact_kind="workbook" purpose="source" sheet="十月請款明細" range="F15"} 為 **3,000 元**（請款總額 − 明細合計）。

另確認活頁簿只有一張可見工作表、無隱藏列或欄位，且上述合計與差額都是直接寫入的數值而非公式；以明細重新計算後，差額確實是 **3,000 元**。
