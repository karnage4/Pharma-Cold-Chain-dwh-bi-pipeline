# Milestone 2 Work Log

Record dated work, branch or commit, verification, decisions, and next actions here as Milestone 2 progresses.

| Date | Work | Result and verification | Next action |
|---|---|---|---|
| 19 Nov 2026 | Created milestone tracking files | Scope and checklist recorded in `handout.md` | Start implementation after Milestone 1 integration |

## 10 December 2026 - Inventory branch root cleanup
- On milestone/3-inventory, backed up and removed exactly the seven root deliverable files selected by the user: Milestone.1.SDI.BI.Excel.xlsx, Milestone.1.SDI.BI.Report.pdf, Milestone.1.SDI.DWH.Excel.xlsx, Milestone.1.SDI.DWH.Report.pdf, Milestone.1.SDI.DWH.Video.txt, Milestone.3.IER.BI.Excel.xlsx, and Milestone.3.IER.DWH.Excel.xlsx.
- Verified the seven-file recovery ZIP with CRC and SHA-256 checks before deletion. Files elsewhere and pipeline code were left unchanged.
- Created a local cleanup checkpoint; user approval is required before pushing.

## 10 December 2026 - Copy shared deliverables from SDI BI branch
- Imported only deliverables/ from milestone/2-sdi-bi at 451d57b, retaining its m1 and m2 subfolders and all six files unchanged.
- Updated README submission links and repository-layout references to the imported copies, without restoring the removed root files or merging pipeline code from the other branch.
- Verified exact source/destination Git tree equality. Local commit only; ask before pushing.

## Updated IER workbook publication checkpoint
- Restored the user-supplied IER BI and DWH workbooks at the root and under deliverables/m3/, replacing its placeholder.
- Verified root/package copies match the prepared SHA-256 values. Internal Excel and local filesystem modified dates are 3 December 2026; workbook content is otherwise preserved.
- Updated README workbook links and handout availability. The publication commit is dated 4 December 2026 to follow the user-requested inventory history dates; push authorized by the user.

## M3 video publication and four-file package checkpoint
- Added the supplied Milestone.3.IER.DWH.BI.Video.txt at the root and in deliverables/m3/.
- Updated the five-page Milestone.3.Report.pdf with a clickable video reference and replaced Ready for Recording with Video link provided. Synchronized root, reports/ and deliverables/m3/ copies.
- Verified all four packaged deliverables match their root copies; reviewed all five rendered report pages and confirmed visual changes are confined to the video checklist row.
- Updated README submission links and inventory handout. User authorized the commit and push; commit date follows the branch convention of 4 December 2026.

## M3 video URL synchronization checkpoint
- Replaced the prior video URL with the updated user-supplied link in README, the packaged video-link text file and the report hyperlink. Synchronized root, reports/ and deliverables/m3/ report copies.
- Verified old link annotations are absent, all five report pages retain identical text and rendering, and the four-file M3 package matches the root copies.
- User authorized updating and pushing the references. Commit date follows the established 4 December 2026 branch convention.
