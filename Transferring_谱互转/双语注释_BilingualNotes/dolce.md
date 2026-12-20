# 命令行用法_Dolce CLI · README.md

[目录_Index](README.md) · [原件_Source](../tools/dolce/README.md)

SHA-256 `145a762b78924684392b0cddf893c20f73bb5ebfc108cbe8d17dd6528121c794`

## L3–L40

| 行号_Lines | 中文_English |
| --- | --- |
| [L3-L4](../tools/dolce/README.md#L3-L4) | 命令行识别简谱或五线谱图片和 PDF，输出文本谱、123 或 MusicXML 等格式。此自包含包面向 Linux x64，可离线使用，无需 Node。_The self-contained Linux x64 CLI reads staff or numbered notation from images and PDFs offline and produces text scores, 123 or MusicXML, among other formats. It needs no Node installation. |
| [L7](../tools/dolce/README.md#L7) | 默认将诗歌本文本谱写入标准输出。_Write a Shige text score to standard output by default. |
| [L8](../tools/dolce/README.md#L8) | 选择格式并写入指定文件。_Choose a format and write to the specified file. |
| [L9](../tools/dolce/README.md#L9) | 识别合唱五线谱 PDF 并保存为 MusicXML。_Recognize a choral staff PDF and save it as MusicXML. |
| [L10](../tools/dolce/README.md#L10) | 在同一进程中批量处理文件和目录，每个文件视为一首曲子。_Process files and directories in one batch, treating each file as one piece. |
| [L11](../tools/dolce/README.md#L11) | 强制走简谱识别流程并输出每首曲子的耗时。_Select numbered notation explicitly and report elapsed time per piece. |
| [L12](../tools/dolce/README.md#L12) | 用参考歌词复核简谱歌词，并记录差异。_Check recognized lyrics against a reference and record discrepancies. |
| [L13](../tools/dolce/README.md#L13) | 互转谱面格式，可根据输出文件的扩展名推断格式。_Convert score formats, optionally inferring the target from the output extension. |
| [L14](../tools/dolce/README.md#L14) | 将排版结果导出为矢量 PDF、PNG、SVG 或 PPTX。_Export the layout as a vector PDF, PNG, SVG or PPTX. |
| [L15](../tools/dolce/README.md#L15) | 导出标准 MIDI，按演唱顺序展开并包含各遍歌词。_Export standard MIDI in performance order with lyrics for each pass. |
| [L16](../tools/dolce/README.md#L16) | 把整本 PDF 或页图目录拆成每首一张图，核对目录以查漏。_Split a PDF or page directory into one image per piece and check for omissions against the contents. |
| [L17](../tools/dolce/README.md#L17) | 列出所有命令行选项。_List all command-line options. |
| [L20-L21](../tools/dolce/README.md#L20-L21) | 支持 JPG、PNG、WebP、BMP、TIF 和 PDF，多页 PDF 仍算一首。默认先找五线谱，全书未发现谱表才转简谱，也可用 --kind 指定。_Read JPG, PNG, WebP, BMP, TIF or PDF. Treat a multipage PDF as one piece. Try staff notation first and switch to numbered notation if no page has a staff, or choose a route with --kind. |
| [L22](../tools/dolce/README.md#L22) | 默认输出 shige，还可选 tomato、123、jpwabc、abc、jly、jcx 或 musicxml。_The default is shige. Other formats include tomato, 123, jpwabc, abc, jly, jcx and musicxml. |
| [L24-L26](../tools/dolce/README.md#L24-L26) | convert 读取多种可编辑谱和 MIDI，可导出谱面文件、带声部名和逐遍歌词的 MIDI 或排版成品。可设置速度、节拍器、歌词、视图、纸张、横向排版和分辨率。_The convert command reads editable notation and MIDI. It exports scores, MIDI with part names and per-pass lyrics, or rendered pages. Options cover tempo, metronome, lyrics, view, paper, landscape orientation and resolution. |
| [L28-L30](../tools/dolce/README.md#L28-L30) | 单张简谱可用 TXT 或 LRC 歌词核对形近字、补漏字。无法确认的差异只报到标准错误流，另可输出 JSON。_For a single numbered page, use TXT or LRC lyrics to resolve similar characters and fill omissions. Report unresolved conflicts to standard error and optionally write a JSON report. |
| [L32-L33](../tools/dolce/README.md#L32-L33) | 按标题拆歌，跨页续接并去掉页码。扫描 PDF 使用内嵌图，页图目录按文件名自然顺序读取。_Split at titles, join continuations across pages and remove page numbers. Read embedded scans from PDFs or use natural filename order for a directory of page images. |
| [L34-L36](../tools/dolce/README.md#L34-L36) | 检查缺号、重号及起始页，必要时指定目录页。可只生成报告，或按指定分辨率输出图片并逐首识别。_Check for missing or duplicate numbers and verify starting pages. Specify contents pages if needed. Produce just a report or render images at a chosen resolution and recognize each piece. |
| [L38](../tools/dolce/README.md#L38) | 用 OMR_MODELS 设置模型目录，默认使用包内的 models 目录。_Set OMR_MODELS to select the model directory. The default is the bundled models directory. |
| [L40](../tools/dolce/README.md#L40) | 上游 Linux 发行包要求 glibc 2.39 或更高版本及系统的 libstdc++。_The upstream Linux package requires glibc 2.39 or later and the system libstdc++. |
