# ABC 转 MusicXML_ABC to MusicXML · abc2xml.py

[目录_Index](README.md) · [原件_Source](../tools/abc/abc2xml.py)

SHA-256 `baec0a62223b9d2e1c3ca690737f71fbcaaa51012a4ef5af4dcfaeda79d35e87`

## L1–L298

| 行号_Lines | 中文_English |
| --- | --- |
| [L1](../tools/abc/abc2xml.py#L1) | 用环境中的 Python 解释器运行脚本。_!/usr/bin/env python |
| [L2](../tools/abc/abc2xml.py#L2) | 源文件采用 Latin-1 编码。_coding=latin-1 |
| [L3-L14](../tools/abc/abc2xml.py#L3-L14) | 版权所有 © 2012–2018 Willem G. Vree。贡献者为 Nils Liberg、Nicolas Froment、Norman Schmidt、Reinier Maliepaard、Martin Tarenskeen、Paul Villiger、Alexander Scheutzow、Herbert Schneider、David Randolph 和 Michael Strasser。本程序为自由软件，可依自由软件基金会发布的 GNU 宽通用公共许可证（LGPL）再分发或修改。发布者希望程序有用，但不提供任何担保，包括适销性或特定用途适用性的默示担保。详见 http://www.gnu.org/licenses/lgpl.html 。_Copyright (C) 2012-2018: Willem G. Vree<br>Contributions: Nils Liberg, Nicolas Froment, Norman Schmidt, Reinier Maliepaard, Martin Tarenskeen,<br>Paul Villiger, Alexander Scheutzow, Herbert Schneider, David Randolph, Michael Strasser<br><br>This program is free software; you can redistribute it and/or modify it under the terms of the<br>Lesser GNU General Public License as published by the Free Software Foundation;<br><br>This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY;<br>without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.<br>See the Lesser GNU General Public License for more details. &lt;http://www.gnu.org/licenses/lgpl.html&gt;. |
| [L28](../tools/abc/abc2xml.py#L28) | 在 Python 3 中立即求出 map 的全部结果。_eager map for python 3 |
| [L34](../tools/abc/abc2xml.py#L34) | 标准输入支持二进制读取时，直接读取字节。_read binary if stdin available! |
| [L42](../tools/abc/abc2xml.py#L42) | 诊断消息处理。_diagnostic messages |
| [L45](../tools/abc/abc2xml.py#L45) | 收集诊断消息。_collect messages |
| [L46](../tools/abc/abc2xml.py#L46) | 仅在作为主程序运行时写到标准输出。_only write to stdout when called as main progeam |
| [L50](../tools/abc/abc2xml.py#L50) | 取出诊断消息字符串，然后清空消息列表。_get string of diagnostic messages, then clear messages |
| [L56](../tools/abc/abc2xml.py#L56) | ABC 文件头、声部和歌词的语法规则。_header, voice and lyrics grammar for ABC |
| [L58](../tools/abc/abc2xml.py#L58) | 捕获并跳过部分语法错误，详见相应的解析表达式。_expressions that catch and skip some syntax errors (see corresponding parse expressions) |
| [L60](../tools/abc/abc2xml.py#L60) | 捕获和弦内位置错误的字符。_catch misplaced chars in chords |
| [L61](../tools/abc/abc2xml.py#L61) | 同样检查用户自定义符号的定义。_same in user defined symbol definition |
| [L62](../tools/abc/abc2xml.py#L62) | 继续检查定义的第二部分。_same, second part |
| [L65](../tools/abc/abc2xml.py#L65) | ABC 文件头中的 field_str 元素稍后用正则表达式匹配。_ABC header (field_str elements are matched later with reg. epr's) |
| [L69](../tools/abc/abc2xml.py#L69) | 一直匹配到字段末尾。_match anything until end of field |
| [L70](../tools/abc/abc2xml.py#L70) | 去掉多余空白。_and strip spacing |
| [L73](../tools/abc/abc2xml.py#L73) | 信息字段。_info fields |
| [L82](../tools/abc/abc2xml.py#L82) | I:score 支持嵌套的分谱组和大谱表标记 {&#42;。_I:score with recursive part groups and {&#42; grand staff marker |
| [L97](../tools/abc/abc2xml.py#L97) | ABC 歌词行中的空白会影响解析。_ABC lyric lines (white space sensitive) |
| [L114](../tools/abc/abc2xml.py#L114) | 调用 leaveWhitespace 前必须先设定解析动作。_parse actions must be set before calling leaveWhitespace |
| [L117](../tools/abc/abc2xml.py#L117) | ABC 声部语法忽略空白，符杠分组由音符和休止符的解析动作判断。_ABC voice (not white space sensitive, beams detected in note/rest parse actions) |
| [L121](../tools/abc/abc2xml.py#L121) | 单行歌词。_lyric line |
| [L122](../tools/abc/abc2xml.py#L122) | 多段歌词。_verses |
| [L123](../tools/abc/abc2xml.py#L123) | 行内字段或一组分段歌词。_inline field or block of lyric verses |
| [L130](../tools/abc/abc2xml.py#L130) | 为提高解析效率，同时匹配占位空格。_includes spacer for parse efficiency |
| [L133](../tools/abc/abc2xml.py#L133) | 排除连音组起始标记 tuplet_start。_no tuplet_start |
| [L137](../tools/abc/abc2xml.py#L137) | 避开点状小节线。_avoid dotted barline |
| [L138](../tools/abc/abc2xml.py#L138) | 特例，加号在旧版语法中标记装饰记号。_special case: plus sign is old style deco marker |
| [L175](../tools/abc/abc2xml.py#L175) | 和弦低音 chord_bass 需使用独立的解析动作。_needs a different parse action |
| [L185](../tools/abc/abc2xml.py#L185) | 避免和虚线小节线混淆。_otherwise ambiguity with dashed barline |
| [L187](../tools/abc/abc2xml.py#L187) | 此处没有小节线，但后接反复跳房子记号，留到下一小节解析。_no barline, but volta follows (volta is parsed in next measure) |
| [L193](../tools/abc/abc2xml.py#L193) | 无需使用 I:linebreak 指令。_no need for I:linebreak !!! |
| [L200](../tools/abc/abc2xml.py#L200) | I:percmap 的参数依次为音符及可选的音名、MIDI 编号和符头。_I:percmap note &#91;step&#93; &#91;midi&#93; &#91;note-head&#93; |
| [L215](../tools/abc/abc2xml.py#L215) | 解析动作将相关结果转换成抽象语法树。_Parse actions to convert all relevant results into an abstract |
| [L216](../tools/abc/abc2xml.py#L216) | 树中的每个节点都是 pObj 实例。_syntax tree where all tree nodes are instances of pObj |
| [L220](../tools/abc/abc2xml.py#L220) | 设为 1 时按原顺序保留解析结果列表。_1 = keep ordered list of results |
| [L235](../tools/abc/abc2xml.py#L235) | 设为 1 时按原顺序保留歌词行列表。_1 = keep ordered list of lyric lines |
| [L241](../tools/abc/abc2xml.py#L241) | 把 !+! 拨弦记号转换成 !plus!。_translate !+! |
| [L247](../tools/abc/abc2xml.py#L247) | 补回用户漏写的小节线。_return barline that user forgot |
| [L263](../tools/abc/abc2xml.py#L263) | 将每个相关的解析结果封装成 pObj。_every relevant parse result is converted into a pObj |
| [L264](../tools/abc/abc2xml.py#L264) | t 存放嵌套的解析结果。_t = list of nested parse results |
| [L265](../tools/abc/abc2xml.py#L265) | name 是当前 pObj 的唯一标识。_name uniqueliy identifies this pObj |
| [L266](../tools/abc/abc2xml.py#L266) | 收集非 pObj 的解析结果。_collect parse results that are not a pObj |
| [L267](../tools/abc/abc2xml.py#L267) | 保存待添加的属性。_new attributes |
| [L268](../tools/abc/abc2xml.py#L268) | 把嵌套的 pObj 作为当前对象的属性。_nested pObj's become attributes of this pObj |
| [L272](../tools/abc/abc2xml.py#L272) | 收集非 pObj 元素，大多是字面量。_collect non-pObj's (mostly literals) |
| [L274](../tools/abc/abc2xml.py#L274) | 仅在存在多个同名 pObj 时保留列表。_only list if more then one pObj |
| [L275](../tools/abc/abc2xml.py#L275) | 创建新属性。_create the new attributes |
| [L276](../tools/abc/abc2xml.py#L276) | 保存嵌套的非 pObj 元素，大多是字面量。_all nested non-pObj's (mostly literals) |
| [L277](../tools/abc/abc2xml.py#L277) | 保留嵌套的有序 pObj，如歌词行。_for nested ordered (lyric) pObj's |
| [L279](../tools/abc/abc2xml.py#L279) | 为 pObj 生成便于阅读的字符串表示。_make a nice string representation of a pObj |
| [L282](../tools/abc/abc2xml.py#L282) | 跳过内置属性。_skip build in attributes |
| [L283](../tools/abc/abc2xml.py#L283) | 略去重复信息。_redundant |
| [L286](../tools/abc/abc2xml.py#L286) | 非 pObj 元素列表 s.t 可能为空。_s.t may be empty (list of non-pObj's) |
| [L290](../tools/abc/abc2xml.py#L290) | 递归调用 __repr__，并将所有字符串转换成 Latin-1。_recursively call __repr__ and convert all strings to latin-1 |
| [L291](../tools/abc/abc2xml.py#L291) | 字符串直接处理，无需递归。_string -&gt; no recursion |
| [L292](../tools/abc/abc2xml.py#L292) | 遇到 pObj 时递归处理。_pObj -&gt; recursive call |
| [L295](../tools/abc/abc2xml.py#L295) | 用全局变量保存上一次匹配到的音符或休止符位置。_global to remember previous match position of a note/rest |
| [L298](../tools/abc/abc2xml.py#L298) | 上个音符在 line 中的匹配位置。_location in string 'line' of previous note match |

## L299–L421

| 行号_Lines | 中文_English |
| --- | --- |
| [L299](../tools/abc/abc2xml.py#L299) | 取出相邻两次音符匹配之间的文本。_string between previous and current note match |
| [L300](../tools/abc/abc2xml.py#L300) | 首个音符从空格处开始匹配。_first note match starts on a space! |
| [L301](../tools/abc/abc2xml.py#L301) | 当前音符在 line 中的匹配位置。_location in string 'line' of current note match |
| [L302](../tools/abc/abc2xml.py#L302) | 两个音符间出现空格时断开符杠。_space somewhere between two notes -&gt; beambreak |
| [L303](../tools/abc/abc2xml.py#L303) | 把断杠标记作为嵌套解析结果插入。_insert beambreak as a nested parse result |
| [L305](../tools/abc/abc2xml.py#L305) | 检查前后两个音符或休止符间是否需要断杠。_detect beambreak between previous and current note/rest |
| [L306](../tools/abc/abc2xml.py#L306) | 丢弃占位空格。_discard spacer |
| [L307](../tools/abc/abc2xml.py#L307) | 同时将断杠标记加入解析结果 t。_adds beambreak to parse result t as side effect |
| [L310](../tools/abc/abc2xml.py#L310) | 检查前后两个音符或休止符间是否需要断杠。_detect beambreak between previous and current note/rest |
| [L311](../tools/abc/abc2xml.py#L311) | 同时将断杠标记加入解析结果 t。_adds beambreak to parse result t as side effect |
| [L314](../tools/abc/abc2xml.py#L314) | 对位置错误的符号发出警告并跳过。_warning for misplaced symbols and skip them |
| [L315](../tools/abc/abc2xml.py#L315) | 仅当捕获的字符串非空时警告。_only warn if catched string not empty |
| [L326](../tools/abc/abc2xml.py#L326) | 小节内的转换由解析动作 doMaat 调用。_transformations of a measure (called by parse action doMaat) |
| [L329](../tools/abc/abc2xml.py#L329) | 将 a 和 b 同时除以它们的最大公约数。_divide a and b by their greatest common divisor |
| [L335](../tools/abc/abc2xml.py#L335) | 保持原时值。_no changes |
| [L336](../tools/abc/abc2xml.py#L336) | 第一个音符或和弦的时值。_duration of first note/chord |
| [L337](../tools/abc/abc2xml.py#L337) | 第二个音符或和弦的时值。_duration of second note/chord |
| [L350](../tools/abc/abc2xml.py#L350) | 放弃本次调整。_give up |
| [L351](../tools/abc/abc2xml.py#L351) | 修改前一个音符或和弦的时值。_change duration of previous note/chord |
| [L352](../tools/abc/abc2xml.py#L352) | 同时修改当前音符或和弦的时值。_and current note/chord |
| [L354](../tools/abc/abc2xml.py#L354) | 将 ABC 的长短节奏标记换算成普通音符时值。_convert broken rhythms to normal note durations |
| [L355](../tools/abc/abc2xml.py#L355) | 保存节奏标记前的最后一个音符或和弦。_the last note/chord before the broken symbol |
| [L356](../tools/abc/abc2xml.py#L356) | 保存长短节奏标记。_the broken symbol |
| [L357](../tools/abc/abc2xml.py#L357) | 记录小节内待删除的长短节奏标记索引。_indexes to broken symbols (to be deleted) in measure |
| [L358](../tools/abc/abc2xml.py#L358) | 遍历小节中的全部元素。_scan all elements in measure |
| [L360](../tools/abc/abc2xml.py#L360) | 此前已遇到长短节奏标记。_a broken symbol was encountered before |
| [L361](../tools/abc/abc2xml.py#L361) | 调整当前和前一个音符、和弦或休止符的时值。_change duration previous note/chord/rest and current one |
| [L364](../tools/abc/abc2xml.py#L364) | 记住最近的音符、和弦或休止符。_remember the last note/chord/rest |
| [L366](../tools/abc/abc2xml.py#L366) | 将节奏标记保存为字符串。_remember the broken symbol (=string) |
| [L367](../tools/abc/abc2xml.py#L367) | 记录标记索引，较大的排在前面。_and its index, highest index first |
| [L368](../tools/abc/abc2xml.py#L368) | 按索引从大到小删除节奏标记。_delete broken symbols from high to low |
| [L370](../tools/abc/abc2xml.py#L370) | 将解析出的音高属性换算为 MIDI 音符编号。_convert parsed pitch attribute to a midi number |
| [L379](../tools/abc/abc2xml.py#L379) | 把不含音高的对象排在最前面。_all non pitch objects first |
| [L382](../tools/abc/abc2xml.py#L382) | 将和弦展开成符合 MusicXML 写法的音符序列。_convert chord to sequence of notes in musicXml-style |
| [L386](../tools/abc/abc2xml.py#L386) | 处理只包含休止符的和弦。_chords containing only rests |
| [L387](../tools/abc/abc2xml.py#L387) | 多个同时出现的休止符合并为一个。_more rests == one rest |
| [L388](../tools/abc/abc2xml.py#L388) | 只输出一个休止符，不写和弦。_just output a single rest, no chord |
| [L390](../tools/abc/abc2xml.py#L390) | 和弦时值。_chord duration |
| [L391](../tools/abc/abc2xml.py#L391) | 和弦的延音线。_chord tie |
| [L392](../tools/abc/abc2xml.py#L392) | 连奏线的终点。_slur endings |
| [L393](../tools/abc/abc2xml.py#L393) | 把仅有的一个和弦音也包装成列表。_when chord has only one note ... |
| [L394](../tools/abc/abc2xml.py#L394) | 将和弦音按音高从高到低排序。_sort chord notes, highest first |
| [L396](../tools/abc/abc2xml.py#L396) | 遍历和弦内的音符、装饰记号、休止符和倚音。_all chord elements (note &#124; decorations &#124; rest &#124; grace note) |
| [L398](../tools/abc/abc2xml.py#L398) | 音符时值乘以和弦时值倍率。_note duration &#42; chord duration |
| [L400](../tools/abc/abc2xml.py#L400) | 给所有和弦音添加延音线。_tie on all chord notes |
| [L401](../tools/abc/abc2xml.py#L401) | 只在首个和弦音上标记连奏线的终点。_slur endings only on first chord note |
| [L402](../tools/abc/abc2xml.py#L402) | 除首音外，其余音均加和弦成员标记。_label all but first as chord notes |
| [L403](../tools/abc/abc2xml.py#L403) | 在首音上保存和弦的全部音高。_remember all pitches of the chord in the first note |
| [L404](../tools/abc/abc2xml.py#L404) | 这些音高用于将误写的延音线改为连奏线。_to implement conversion of erroneous ties to slurs |
| [L408](../tools/abc/abc2xml.py#L408) | 记录和弦位置及其中的音符、装饰记号和倚音。_chord position, &#91;note&#124;decotation&#124;grace note&#93; |
| [L409](../tools/abc/abc2xml.py#L409) | 按索引从大到小插入。_insert from high to low |
| [L411](../tools/abc/abc2xml.py#L411) | 在和弦对象后面插入各个和弦音。_insert chord notes after chord |
| [L412](../tools/abc/abc2xml.py#L412) | 移除和弦对象本身。_remove chord itself |
| [L414](../tools/abc/abc2xml.py#L414) | t 来自 Group()，小节内容在 t&#91;0&#93; 中。_t is a Group() result -&gt; the measure is in t&#91;0&#93; |
| [L415](../tools/abc/abc2xml.py#L415) | 将所有长短节奏标记换算成常规时值并移除标记。_remove all broken rhythms and convert to normal durations |
| [L416](../tools/abc/abc2xml.py#L416) | 按 MusicXML 的方式把和弦展开为音符序列。_replace chords by note sequences in musicXML style |
| [L418](../tools/abc/abc2xml.py#L418) | t 来自 Group()，倚音序列在 t&#91;0&#93; 中。_t is a Group() result -&gt; the grace sequence is in t&#91;0&#93; |
| [L419](../tools/abc/abc2xml.py#L419) | 倚音序列中也可能包含和弦。_a grace sequence may have chords |
| [L420](../tools/abc/abc2xml.py#L420) | 为倚音序列中的所有音符添加标记。_flag all notes within the grace sequence |
| [L421](../tools/abc/abc2xml.py#L421) | 设置 grace 属性。_set grace attribute |

## L422–L588

| 行号_Lines | 中文_English |
| --- | --- |
| [L422](../tools/abc/abc2xml.py#L422) | 解开解析结果的分组。_ungroup the parse result |
| [L424](../tools/abc/abc2xml.py#L424) | 生成 MusicXML。_musicXML generation |
| [L427](../tools/abc/abc2xml.py#L427) | 用常量表将 ABC 和弦符号映射到 MusicXML 的 kind，减少重复代码。_avoid some typing work: returns mapping constant {ABC chordsyms -&gt; musicXML kind} |
| [L464](../tools/abc/abc2xml.py#L464) | 为支持多种方向指示类型而作的变通处理。_ugly hack to provide for multiple direction types |
| [L465](../tools/abc/abc2xml.py#L465) | 为各项演奏指示创建 direction-type 元素。_add direction types |
| [L481](../tools/abc/abc2xml.py#L481) | lyr 表示完整的一行歌词。_lyr = one full line of lyrics |
| [L482](../tools/abc/abc2xml.py#L482) | 音节计数器。_syl counter |
| [L483](../tools/abc/abc2xml.py#L483) | 每处理一行歌词都重新遍历该声部。_reiterate the voice block for each lyrics line |
| [L493](../tools/abc/abc2xml.py#L493) | 正则表达式 (?&lt;!...) 表示前面不能匹配括号内的模式。_(?&lt;!...) means: not preceeded by ... |
| [L495](../tools/abc/abc2xml.py#L495) | 匹配夹有空格的小节线。_barlines with spaces |
| [L496](../tools/abc/abc2xml.py#L496) | 修正误放在长短节奏标记或倚音结束符后的连奏线。_repair slurs when after broken sign or grace-close |
| [L497](../tools/abc/abc2xml.py#L497) | 将多小节休止展开为逐小节休止。_replace a multi-measure rest by single measure rests |
| [L500](../tools/abc/abc2xml.py#L500) | 删除小节线表达式中的空格。_squash spaces in barline expressions |
| [L507](../tools/abc/abc2xml.py#L507) | 用 %5d 转义右方括号，假定字段本身不含该字符串。_hope nobody uses %5d in a field |
| [L508](../tools/abc/abc2xml.py#L508) | 匹配注释。_comments |
| [L509](../tools/abc/abc2xml.py#L509) | 匹配信息字段，包括歌词。_information field, including lyrics |
| [L510](../tools/abc/abc2xml.py#L510) | 指令以两个百分号开头，后面紧接非百分号字符。_directive: ^%% folowed by not a % |
| [L511](../tools/abc/abc2xml.py#L511) | 依次保存结果行、是否遇到 X:、乐谱续行状态和字段续行状态。_result lines, X-encountered, music continuation, field continuation |
| [L512](../tools/abc/abc2xml.py#L512) | 分别缓存乐谱行和字段行。_music line, field line |
| [L515](../tools/abc/abc2xml.py#L515) | 空行表示本曲结束。_end of tune (empty line) |
| [L517](../tools/abc/abc2xml.py#L517) | 两曲之间没有空行，遇到第二个 X: 就停止。_second tune starts without an empty line !! |
| [L518](../tools/abc/abc2xml.py#L518) | 开始处理第一首曲子。_start first tune |
| [L519](../tools/abc/abc2xml.py#L519) | 将 %% 指令改写为 I: 字段。_replace %% -&gt; I: |
| [L520](../tools/abc/abc2xml.py#L520) | 去除注释。_remove comment |
| [L522](../tools/abc/abc2xml.py#L522) | 移除旧式右对齐标记。_remove old syntax for right adjusting |
| [L523](../tools/abc/abc2xml.py#L523) | 跳过空行。_empty line |
| [L526](../tools/abc/abc2xml.py#L526) | 按用户用 --meta 定义的映射把 ABC 字段归入相应 XML 元数据类型。_respect the (user defined --meta) mapping of various ABC fields to XML meta data types |
| [L528](../tools/abc/abc2xml.py#L528) | 同类信息字段之间用换行符连接。_concatenate multiple info fields with new line as separator |
| [L529](../tools/abc/abc2xml.py#L529) | W: 歌词已存入元数据，跳过后续解析。_skip W: lyrics |
| [L530](../tools/abc/abc2xml.py#L530) | 处理字段续行。_field continuation |
| [L533](../tools/abc/abc2xml.py#L533) | 一行只含一个字段。_single field on a line |
| [L534](../tools/abc/abc2xml.py#L534) | 转为行内字段，转义所有右方括号。_field -&gt; inline_field, escape all '&#93;' |
| [L535](../tools/abc/abc2xml.py#L535) | 正在处理旧式反斜杠信息续行。_old style &#92;-info-continuation active |
| [L536](../tools/abc/abc2xml.py#L536) | 检查下一行是否继续当前字段。_possible further &#92;-info-continuation |
| [L537](../tools/abc/abc2xml.py#L537) | 去掉字段前缀和末尾反斜杠，拼接续行正文。_add continuation, remove .: and &#92; |
| [L541](../tools/abc/abc2xml.py#L541) | 检查旧式反斜杠续行的起点。_first encounter of old style &#92;-info-continuation |
| [L542](../tools/abc/abc2xml.py#L542) | 移除字段末尾续行符和行内方括号。_remove continuation from field and inline brackets |
| [L544](../tools/abc/abc2xml.py#L544) | x2 是一行新的乐谱正文。_x2 is a new music line |
| [L545](../tools/abc/abc2xml.py#L545) | 结束字段续行，只拼接相邻的旧式信息续行。_stop &#92;-continuations (-&gt; only adjacent &#92;-info-continuations are joined) |
| [L560](../tools/abc/abc2xml.py#L560) | 查找标志文件头结束的 K: 字段。_look for end of header K: |
| [L561](../tools/abc/abc2xml.py#L561) | 没有 K: 字段。_no K: present |
| [L562](../tools/abc/abc2xml.py#L562) | h&#91;1&#93; 对应第一个 K: 字段。_h&#91;1&#93; is the first K: |
| [L563](../tools/abc/abc2xml.py#L563) | 其余文本属于乐谱正文。_the rest is body text |
| [L566](../tools/abc/abc2xml.py#L566) | 筛出声部和 MIDI 定义。_filter voice- and midi-definitions |
| [L567](../tools/abc/abc2xml.py#L567) | 将定义从文件头移到 vfs。_from the header to vfs |
| [L568](../tools/abc/abc2xml.py#L568) | 打击乐映射 percmap 也一并移出。_and also percmap |
| [L569](../tools/abc/abc2xml.py#L569) | 其他字段保留在文件头。_all other fields stay in header |
| [L570](../tools/abc/abc2xml.py#L570) | 重新拼接文件头。_restore the header |
| [L571](../tools/abc/abc2xml.py#L571) | 把移出的声部和 MIDI 定义放到 ABC 正文之前。_prepend voice/midi from header before abctext |
| [L574](../tools/abc/abc2xml.py#L574) | ABC 中没有定义任何声部。_abc has no voice defs at all |
| [L575](../tools/abc/abc2xml.py#L575) | 去掉开头文本中的行内字段。_remove inline fields from starting text, if any |
| [L576](../tools/abc/abc2xml.py#L576) | 虽有声部定义，但正文没有以 V: 开头。_abc with voices has no V: at start |
| [L578](../tools/abc/abc2xml.py#L578) | 从 V: 字段提取声部 ID，跳过冒号后的空白。_get voice id from V: field (skip spaces betwee V: and ID) |
| [L579](../tools/abc/abc2xml.py#L579) | 按声部 ID 保存该声部的 ABC 文本片段列表。_{voice id -&gt; &#91;voice abc string&#93;} |
| [L580](../tools/abc/abc2xml.py#L580) | 记录声部在文档中的出现顺序。_mark document order of voices |
| [L581](../tools/abc/abc2xml.py#L581) | 在每个 V: 字段处切分，并保留字段本身。_split on every V-field (V-fields included in split result list) |
| [L584](../tools/abc/abc2xml.py#L584) | 收集 K: 之后、首个 V: 之前的所有 P: 段落标记。_all P:-marks after K: but before first V: |
| [L585](../tools/abc/abc2xml.py#L585) | 将 P: 标记放到第一声部的正文之前。_prepend P:-marks to the text of the first voice |
| [L586](../tools/abc/abc2xml.py#L586) | 移走这些 P: 标记，将剩余文本放回文件头。_clear all P:-marks from text between K: and first V: and put text in the header |
| [L588](../tools/abc/abc2xml.py#L588) | xs 以空字符串开头，随后交替存放 V: 字段和声部正文。_xs = &#91;'', V-field, voice abc, V-field, voice abc, ...&#93; |

## L590–L716

| 行号_Lines | 中文_English |
| --- | --- |
| [L590](../tools/abc/abc2xml.py#L590) | 从 V: 字段读取声部 ID。_get voice ID from V-field |
| [L591](../tools/abc/abc2xml.py#L591) | 当前声部定义缺少 ID。_voice def has no ID |
| [L592](../tools/abc/abc2xml.py#L592) | 按声部 ID 收集 ABC 正文，保留 V: 字段。_collect abc-text for each voice id (include V-fields) |
| [L593](../tools/abc/abc2xml.py#L593) | 记录每个声部 ID 首次出现的顺序。_store document order of first occurrence of voice id |
| [L596](../tools/abc/abc2xml.py#L596) | 恢复文档中的声部顺序。_restore document order of voices |
| [L598](../tools/abc/abc2xml.py#L598) | 拼接同一声部的全部 ABC 文本。_all abc of one voice |
| [L599](../tools/abc/abc2xml.py#L599) | 将连奏线标记移到紧邻音符的位置。_put slurs right after the notes |
| [L607](../tools/abc/abc2xml.py#L607) | 调整 m2 的连奏线编号以免重复。_make unique slurnums in m2 |
| [L608](../tools/abc/abc2xml.py#L608) | 设置 m2 中所有声部编号。_set all voice number elements in m2 |
| [L610](../tools/abc/abc2xml.py#L610) | 收集 m1 中的所有歌词元素。_all lyric elements in m1 |
| [L611](../tools/abc/abc2xml.py#L611) | 找到 m1 中最大的歌词编号。_highest lyric number in m1 |
| [L612](../tools/abc/abc2xml.py#L612) | 更新 m2 的歌词元素。_update lyric elements in m2 |
| [L616](../tools/abc/abc2xml.py#L616) | 计算 m1 的总时值，扣除所有 backup 回退量。_determine the total duration of m1, subtract all backups |
| [L620](../tools/abc/abc2xml.py#L620) | nns 记录 m2 中实际音符的数量。_nns = number of real notes in m2 |
| [L621](../tools/abc/abc2xml.py#L621) | 遍历 m2 的全部元素。_scan all elements of m2 |
| [L623](../tools/abc/abc2xml.py#L623) | 普通声部合并时跳过谱表属性。_no attribute merging for normal voices |
| [L624](../tools/abc/abc2xml.py#L624) | 合并成大谱表时则需保留各谱表的谱号属性。_but we do merge (clef) attributes for a grand staff |
| [L628](../tools/abc/abc2xml.py#L628) | 暂存待合并的元素。_buffer elements to be merged |
| [L629](../tools/abc/abc2xml.py#L629) | 仅当 m2 含实际音符时合并。_only merge if m2 contains any real notes |
| [L630](../tools/abc/abc2xml.py#L630) | 仅当 m1 的时值为正时插入 backup。_only insert backup if duration of m1 &gt; 0 |
| [L634](../tools/abc/abc2xml.py#L634) | 合并暂存的 m2 元素。_merge buffered elements of m2 |
| [L635](../tools/abc/abc2xml.py#L635) | 叠加声部为空时仍要合并反复记号。_merge repeat in empty overlay |
| [L637](../tools/abc/abc2xml.py#L637) | 合并分谱，is_grand 为真时生成大谱表。_merge parts, make grand staff when is_grand true |
| [L639](../tools/abc/abc2xml.py#L639) | 清理附加谱表的属性，保留谱号和谱表细节。_for the time being we only keep clef attributes |
| [L643](../tools/abc/abc2xml.py#L643) | 保留 clef 谱号属性。_keep clef attribute |
| [L644](../tools/abc/abc2xml.py#L644) | 保留 staff-details 谱表细节。_keep staff-details attribute |
| [L645](../tools/abc/abc2xml.py#L645) | 移除编号较大谱表中的其他属性。_delete all other attrinutes for higher staff numbers |
| [L646](../tools/abc/abc2xml.py#L646) | 删除空的 attributes 节点。_remove empty attributes element |
| [L650](../tools/abc/abc2xml.py#L650) | 大谱表合并前清理后续分谱的属性，保留谱号和谱表细节。_delete all attributes except clef |
| [L651](../tools/abc/abc2xml.py#L651) | 第二份分谱比第一份长。_second part longer than first one |
| [L652](../tools/abc/abc2xml.py#L652) | 给第一份分谱补上空小节。_append empty measures |
| [L654](../tools/abc/abc2xml.py#L654) | 查找第一份分谱中最大的连奏线编号。_find highest slur num in first part |
| [L656](../tools/abc/abc2xml.py#L656) | 取出第一份分谱中的所有声部编号元素。_all voice number elements in first part |
| [L657](../tools/abc/abc2xml.py#L657) | 求第一份分谱中最大的声部编号。_highest voice number in first part |
| [L658](../tools/abc/abc2xml.py#L658) | 逐小节将 p2 合入 p1。_merge all measures of p2 into p1 |
| [L659](../tools/abc/abc2xml.py#L659) | 合并可能改变 p1 中的连奏线编号。_may change slur numbers in p1 |
| [L663](../tools/abc/abc2xml.py#L663) | 没有声部映射。_no voice mapping |
| [L678](../tools/abc/abc2xml.py#L678) | 仅处理叠加声部时，将 msre 合入分谱末小节。_merge msre into last measure of part, only for overlays |
| [L679](../tools/abc/abc2xml.py#L679) | 与单声部处理相同，依据连奏线栈深度确定编号。_slur numbers determined by the slurstack size (as in a single voice) |
| [L680](../tools/abc/abc2xml.py#L680) | 分谱的最后一小节。_last measure in part |
| [L681](../tools/abc/abc2xml.py#L681) | 用 s.overlayVNum 作为声部编号偏移量。_voice offset = s.overlayVNum |
| [L684](../tools/abc/abc2xml.py#L684) | 为该符干方向初始化连奏线栈。_initialize slurstack for stem |
| [L685](../tools/abc/abc2xml.py#L685) | 统计所有叠加声部中尚未闭合的连奏线。_number of open slurs in all (overlay) voices |
| [L689](../tools/abc/abc2xml.py#L689) | vids 保存声部 ID 列表，vdef 将 ID 映射到全名、简称和定义。_vids = &#91;vid&#93;, vdef = {vid -&gt; (name, subname, voicedef)} |
| [L690](../tools/abc/abc2xml.py#L690) | 只考虑已经定义的声部。_only consider defined voices |
| [L692](../tools/abc/abc2xml.py#L692) | 取组内第一个声部 ID。_first vid of the group |
| [L693](../tools/abc/abc2xml.py#L693) | 重命名 vid0 时保留其声部定义 vdef0。_keep de voice definition (vdef0) when renaming vid0 |
| [L696](../tools/abc/abc2xml.py#L696) | 选取遇到的第一个非空名称。_first non empty name encountered will become |
| [L697](../tools/abc/abc2xml.py#L697) | 该名称同时用作合并组和组内第一声部 vid0 的名称。_name of merged group == name of first voice in group (vid0) |
| [L701](../tools/abc/abc2xml.py#L701) | 将解析子树转换成 s.grands 所需的列表。_transform parse subtree into list needed for s.grands |
| [L703](../tools/abc/abc2xml.py#L703) | 修改 p.objs&#91;i&#93; 会改变原树，给局部变量 x 重新赋值不会。_changing p.objs &#91;i&#93; alters the tree. changing x has no effect on the tree. |
| [L705](../tools/abc/abc2xml.py#L705) | 先取得当前 pObj 的转换结果。_first get transformation results of current pObj |
| [L706](../tools/abc/abc2xml.py#L706) | x.objs 按顺序保存 x 内嵌的解析结果。_x.objs contains ordered list of nested parse results within x |
| [L707](../tools/abc/abc2xml.py#L707) | 获取大谱表中的声部 ID。_the voice ids in the grand staff |
| [L708](../tools/abc/abc2xml.py#L708) | 获取这些声部的名称。_the names of those voices |
| [L709](../tools/abc/abc2xml.py#L709) | 仅一个声部有名称时，接受这一大谱表分组。_accept as grand staff when only one of the voices has a name |
| [L711](../tools/abc/abc2xml.py#L711) | 将声部 ID 作为列表追加，跳过开头的 { 或 {&#42; 标记。_append voice ids as a list (discard first item '{' or '{&#42;') |
| [L713](../tools/abc/abc2xml.py#L713) | 用组内第一声部替换其余声部，此操作会修改解析树。_replace voices by first one in the grand group (this modifies the parse tree) |
| [L715](../tools/abc/abc2xml.py#L715) | 未合成大谱表时，将所有声部 ID 展开加入结果。_extend current result with all voice ids of rejected grand staff |
| [L716](../tools/abc/abc2xml.py#L716) | 将转换后的 pObj 内容并入当前结果。_extend current result with transformed pObj |

## L717–L868

| 行号_Lines | 中文_English |
| --- | --- |
| [L717](../tools/abc/abc2xml.py#L717) | 追加非 pObj 元素，即声部 ID 字符串。_append the non pObj (== voice id string) |
| [L720](../tools/abc/abc2xml.py#L720) | 将解析树转换成 s.staves 所需的列表。_transform parse tree into list needed for s.staves |
| [L722](../tools/abc/abc2xml.py#L722) | 结构和处理说明与 mkGrand 相同。_structure and comments identical to mkGrand |
| [L736](../tools/abc/abc2xml.py#L736) | 将解析树转换成 s.groups 所需的列表。_transform parse tree into list needed for s.groups |
| [L743](../tools/abc/abc2xml.py#L743) | 此处名称为 grand 的节点表示未获接受的大谱表分组。_x.name == 'grand' == rejected grand staff |
| [L748](../tools/abc/abc2xml.py#L748) | 音名范围为 A 至 G，八度编号为 1 至 8。_&#91;A-G&#93; (1...8) |
| [L751](../tools/abc/abc2xml.py#L751) | 先加两个八度以避免负数。_two octaves extra to avoid negative numbers |
| [L752](../tools/abc/abc2xml.py#L752) | 换算后再减去这两个八度。_subtract two octaves again |
| [L755](../tools/abc/abc2xml.py#L755) | 移除分谱内重复定义的乐器。_remove redundant instruments from a part |
| [L759](../tools/abc/abc2xml.py#L759) | 只处理分谱 pid 中的乐器。_only instruments from part pid |
| [L760](../tools/abc/abc2xml.py#L760) | 跳过打击乐器。_only consider non percussion instruments |
| [L762](../tools/abc/abc2xml.py#L762) | 当前分谱已定义此 MIDI 乐器。_midi instrument already defined in this part |
| [L763](../tools/abc/abc2xml.py#L763) | 记录 instId 应替换成的已有乐器 ID。_remember to replace instId by inst (see below) |
| [L764](../tools/abc/abc2xml.py#L764) | 删除多余的 instId。_instId is redundant |
| [L765](../tools/abc/abc2xml.py#L765) | 收集本分谱中的不同乐器。_collect unique instruments in this part |
| [L766](../tools/abc/abc2xml.py#L766) | 只使用一种非打击乐器时可省略音符上的乐器标签。_only one instrument used -&gt; no instrument tags needed in notes |
| [L767](../tools/abc/abc2xml.py#L767) | 从只有一种或没有乐器的分谱中移除音符的 instrument 标签。_no instrument tag needed for one- or no-instrument parts |
| [L770](../tools/abc/abc2xml.py#L770) | 将所有冗余乐器 ID 换成保留的 ID。_replace all redundant instrument Id's |
| [L775](../tools/abc/abc2xml.py#L775) | 按琴弦分别保存占用区间 (t1, t2) 列表。_&#91;&#91;(t1, t2) ...&#93; for each string &#93; |
| [L776](../tools/abc/abc2xml.py#L776) | 记录每根弦在 snaarVrij 中的查询索引。_index in snaarVrij for each string |
| [L777](../tools/abc/abc2xml.py#L777) | 当前正在分配琴弦的谱表。_staff being allocated |
| [L778](../tools/abc/abc2xml.py#L778) | 每个声部开始时重置 snaarIx。_reset snaarIx at start of each voice |
| [L782](../tools/abc/abc2xml.py#L782) | 为新谱表初始化分弦状态。_initialize for new staff |
| [L787](../tools/abc/abc2xml.py#L787) | 检查琴弦 snaar 在 t1 到 t2 之间是否空闲。_see if string snaar is free between t1 and t2 |
| [L791](../tools/abc/abc2xml.py#L791) | 跳过已经结束的占用区间，查找覆盖或晚于 t1 的区间。_te_prev &lt; t1 &lt;= te |
| [L792](../tools/abc/abc2xml.py#L792) | tb ≤ t1 &lt; te，新音起点落在已有占用区间内。_tb &lt;= t1 &lt; te |
| [L793](../tools/abc/abc2xml.py#L793) | t1 &lt; tb &lt; t2，已有占用区间从新音中间开始。_t1 &lt; tb &lt; t2 |
| [L794](../tools/abc/abc2xml.py#L794) | 保存当前位置，供下次查询继续使用。_remember position for next call |
| [L795](../tools/abc/abc2xml.py#L795) | 新音完全落在上次占用结束与下次占用开始之间，可在这里插入。_te_prev &lt; t1 &lt; t2 &lt; tb |
| [L800](../tools/abc/abc2xml.py#L800) | 强制把时段 (t1, t2) 的音符分配到琴弦 snaar。_force allocation of note (t1,t2) on string snaar |
| [L803](../tools/abc/abc2xml.py#L803) | 略过早于新音起点结束的占用区间。_te_prev &lt; t1 &lt;= te |
| [L834](../tools/abc/abc2xml.py#L834) | abcm2ps 的 A4 纸默认页面格式。_the abcm2ps page formatting defaults for A4 |
| [L837](../tools/abc/abc2xml.py#L837) | 作曲者字段的映射固定不变。_mapping of composer is fixed |
| [L838](../tools/abc/abc2xml.py#L838) | 允许使用的 MusicXML 元数据类型。_valid MusicXML meta data types |
| [L839](../tools/abc/abc2xml.py#L839) | 默认采用吉他定弦。_default string tuning (guitar) |
| [L842](../tools/abc/abc2xml.py#L842) | 由命令行选项 -p 设定。_set by command line option -p |
| [L845](../tools/abc/abc2xml.py#L845) | 四分音符的 XML 时值为 2³ × 3² × 5 × 7，可精确表示五、七、九连音。_xml duration of 1/4 note, 2^3 &#42; 3^2 &#42; 5 &#42; 7 =&gt; 5,7,9 tuplets |
| [L846](../tools/abc/abc2xml.py#L846) | 以 ABC 音高元组为键保存尚未闭合的延音线所用的变音量。_{abc pitch tuple -&gt; alteration} for all open ties |
| [L847](../tools/abc/abc2xml.py#L847) | 各叠加声部分别维护尚未闭合的连奏线编号栈。_stack of open slur numbers per (overlay) voice |
| [L848](../tools/abc/abc2xml.py#L848) | 在元素层识别到连奏线时，记录待起始的线型。_type of slurs to start (when slurs are detected at element-level) |
| [L849](../tools/abc/abc2xml.py#L849) | 时值换算比例的分子。_time modification, numerator |
| [L850](../tools/abc/abc2xml.py#L850) | 时值换算比例的分母。_time modification, denominator |
| [L851](../tools/abc/abc2xml.py#L851) | 连音组中剩余的音符数。_number of tuplet notes remaining |
| [L852](../tools/abc/abc2xml.py#L852) | 震音记号的斜杠数。_number of bars for tremolo |
| [L853](../tools/abc/abc2xml.py#L853) | 标记震音序列，供后续将时值加倍。_mark tremolo sequence (for duration doubling) |
| [L854](../tools/abc/abc2xml.py#L854) | 按 (时值, 修饰元素) 保存所有连音组修饰信息。_all tuplet modifiers with corresp. durations: &#91;(duration, modifier), ...&#93; |
| [L855](../tools/abc/abc2xml.py#L855) | 设为 1 表示不规则连音组。_1 if an irregular tuplet |
| [L856](../tools/abc/abc2xml.py#L856) | 连音组的 normal-type，即常规单位音符的时值类型。_the normal-type of a tuplet (== duration type of a normal tuplet note) |
| [L857](../tools/abc/abc2xml.py#L857) | 默认单位音长。_default unit length |
| [L858](../tools/abc/abc2xml.py#L858) | 当前声部的单位音长。_unit length of current voice |
| [L859](../tools/abc/abc2xml.py#L859) | 调号隐含的升降变化。_alterations implied by key |
| [L860](../tools/abc/abc2xml.py#L860) | 临时变音记号引起的升降变化。_temporarily alterations |
| [L861](../tools/abc/abc2xml.py#L861) | 尚未闭合的反复跳房子括号。_open volta bracket |
| [L862](../tools/abc/abc2xml.py#L862) | 曲名。_title of music |
| [L863](../tools/abc/abc2xml.py#L863) | 按创作者类型记录姓名文本。_{creator-type -&gt; creator string} |
| [L864](../tools/abc/abc2xml.py#L864) | 按元数据类型保存对应文本。_{metadata-type -&gt; string} |
| [L865](../tools/abc/abc2xml.py#L865) | 按歌词编号记录音节之间是否有连字符，有则为 1。_{lyric number -&gt; 1 if dash between syllables} |
| [L866](../tools/abc/abc2xml.py#L866) | 用户定义的符号。_user defined symbols |
| [L867](../tools/abc/abc2xml.py#L867) | 保留前一个连杠音符的 XML 元素，以便修正符杠起始或延续状态。_xml element of previous beamed note to correct beams (start, continue) |
| [L868](../tools/abc/abc2xml.py#L868) | 保留上一个歌词元素，以便添加或修正延长线起始或延续状态。_xml element of previous lyric to add/correct extend type (start, continue) |

## L869–L970

| 行号_Lines | 中文_English |
| --- | --- |
| [L869](../tools/abc/abc2xml.py#L869) | 记住倚音组中出现的断杠标记 bbrk。_remember any bbrk in a grace sequence |
| [L870](../tools/abc/abc2xml.py#L870) | 设为 1 时下一小节另起一行。_1 if next measure should start with a line break |
| [L871](../tools/abc/abc2xml.py#L871) | 待附加到下一个音符的装饰记号。_decorations for the next note |
| [L872](../tools/abc/abc2xml.py#L872) | 上一小节。_the previous measure |
| [L873](../tools/abc/abc2xml.py#L873) | 若 ABC 显式指定换行，在 XML 中写入相应的 supports 标签。_issue supports-tag in xml file when abc uses explicit linebreaks |
| [L874](../tools/abc/abc2xml.py#L874) | 收集曲谱中的 %%staves 或 %%score 指令。_collected %%staves or %%score instructions from score |
| [L875](../tools/abc/abc2xml.py#L875) | staves 的每个子列表列出要合并到同一谱表的声部名称。_staves = &#91;&#91;voice names to be merged into one stave&#93;&#93; |
| [L876](../tools/abc/abc2xml.py#L876) | 合并后的分谱名列表，穿插花括号和方括号标记分组。_list of merged part names with interspersed {&#91; and }&#93; |
| [L877](../tools/abc/abc2xml.py#L877) | 各子列表列出要合并成一个大谱表的声部 ID。_&#91;&#91;vid1, vid2, ..&#93;, ...&#93; voiceIds to be merged in a grand staff |
| [L878](../tools/abc/abc2xml.py#L878) | 将大谱表中的每个声部 ID 映射到其谱表编号。_map each voice id in a grand staff to a staff number |
| [L879](../tools/abc/abc2xml.py#L879) | 按声部 ID 记录所在大谱表的谱表总数。_map each voice id in a grand staff to total number of staves |
| [L880](../tools/abc/abc2xml.py#L880) | 从 ABC 指令读取的排版设置。_formatting from abc directives |
| [L881](../tools/abc/abc2xml.py#L881) | 一个小节的时值。_duration of one measure |
| [L882](../tools/abc/abc2xml.py#L882) | 由谱号决定的八度移调量。_octave transposition (by clef) |
| [L883](../tools/abc/abc2xml.py#L883) | 当前分谱的 MIDI 通道号、音色编号、音量和声像。_MIDI channel nr, program nr, volume, panning for the current part |
| [L884](../tools/abc/abc2xml.py#L884) | 当前声部在 ABC 中的 ID。_abc voice id for the current voice |
| [L885](../tools/abc/abc2xml.py#L885) | 当前声部对应的 XML 分谱 ID。_xml part id for the current voice |
| [L886](../tools/abc/abc2xml.py#L886) | 在每个音符中插入 &lt;cue/&gt; 提示音标签。_insert &lt;cue/&gt; tag in each note |
| [L887](../tools/abc/abc2xml.py#L887) | 设为 1 表示启用打击乐。_1 if percussion enabled |
| [L888](../tools/abc/abc2xml.py#L888) | 按分谱 ID、ABC 音高和 XML 八度查找 ABC 谱位、MIDI 音符编号和 XML 符头。_(part-id, abc_pitch, xml-octave) -&gt; (abc staff step, midi note number, xml notehead) |
| [L889](../tools/abc/abc2xml.py#L889) | 表示已找到至少一条 I:percmap 指令。_at least one I:percmap has been found |
| [L890](../tools/abc/abc2xml.py#L890) | 从声部 ID 查找分谱 ID。_voice_id -&gt; part_id |
| [L891](../tools/abc/abc2xml.py#L891) | 按乐器 ID 记录使用过的乐器及其分谱、声部、通道和 MIDI 编号。_inst_id -&gt; (part_id, voice_id, channel, midi_number), remember instruments used |
| [L892](../tools/abc/abc2xml.py#L892) | 变调夹所在的品位。_fret position of the capodastro |
| [L893](../tools/abc/abc2xml.py#L893) | 记录每根空弦的 MIDI 音符编号。_midi numbers of strings |
| [L894](../tools/abc/abc2xml.py#L894) | 按 MIDI 音高从高到低排列各弦的 (音符编号, 弦号)。_ordered midi numbers of strings &#91;(midi_num, string_num), ...&#93; (midi_num from high to low) |
| [L895](../tools/abc/abc2xml.py#L895) | 对指法谱强制分配弦号和品位。_force string/fret allocations for tab staves |
| [L896](../tools/abc/abc2xml.py#L896) | 控制和弦内各音的排列顺序。_order notes in a chord |
| [L897](../tools/abc/abc2xml.py#L897) | 写 XML 时需要分发给每个和弦音的装饰记号。_decos that should be distributed to all chord notes for xml |
| [L899](../tools/abc/abc2xml.py#L899) | 将 MIDI 第 10 通道的标准打击乐音色名称映射到对应编号。_{name -&gt; midi number} of standard channel 10 sound names |
| [L900](../tools/abc/abc2xml.py#L900) | XML 起止时点以 divisions 为单位。_(XML begin time, XML end time) in divisions |
| [L901](../tools/abc/abc2xml.py#L901) | 指法谱的谱表标识使用分谱 ID，即 pid。_== pid (part ID) for a tab staff |
| [L904](../tools/abc/abc2xml.py#L904) | perc=off 会禁用打击乐映射，参见 doClef。_percussion map switched off by perc=off (see doClef) |
| [L905](../tools/abc/abc2xml.py#L905) | 查询 percmap 时计入 octave= 指定的移调。_honour the octave= transposition when querying percmap |
| [L910](../tools/abc/abc2xml.py#L910) | 为当前分谱中尚未映射的音符补充打击乐映射。_add percussion map for unmapped notes in this part |
| [L915](../tools/abc/abc2xml.py#L915) | 依据谱号校正音名 step。_correct step value for clef |
| [L927](../tools/abc/abc2xml.py#L927) | vnum 是延音线开始时所在的叠加声部编号。_vnum = overlay voice number when tie started |
| [L928](../tools/abc/abc2xml.py#L928) | 同一叠加声部内的延音沿用原音的变音量。_tied note in the same overlay -&gt; same alteration |
| [L931](../tools/abc/abc2xml.py#L931) | 音符上明确写出的变音量。_explicit notated alteration |
| [L932](../tools/abc/abc2xml.py#L932) | 临时变音记号产生的变音量。_temporary alteration |
| [L933](../tools/abc/abc2xml.py#L933) | 调号隐含的变音量。_alteration implied by the key |
| [L939](../tools/abc/abc2xml.py#L939) | 已收集的装饰记号。_decorations encountered so far |
| [L940](../tools/abc/abc2xml.py#L940) | 和弦内各音可能携带的装饰记号。_possible decorations of notes of a chord |
| [L941](../tools/abc/abc2xml.py#L941) | 添加装饰记号，同时展开用户定义的符号。_add decorations, translate used defined symbols |
| [L944](../tools/abc/abc2xml.py#L944) | 未明确标注弦号时，强制分配品位与琴弦。_force fret/string allocation if explicit string decoration is missing |
| [L952](../tools/abc/abc2xml.py#L952) | 连音组仅统计非倚音的独立起音，和弦附属音不重复计数。_count tuplet notes only on non-chord, non grace notes |
| [L954](../tools/abc/abc2xml.py#L954) | 遇到首个不启动新震音对的音符时，结束当前震音对。_tremolo pair ends at first note that is not a new tremolo pair (s.trem &gt; 0) |
| [L955](../tools/abc/abc2xml.py#L955) | 音符在 ABC 中的时值。_abc dutation of note |
| [L956](../tools/abc/abc2xml.py#L956) | 将成对震音的时值加倍。_double duration of tremolo duplets |
| [L957](../tools/abc/abc2xml.py#L957) | 兼容不规范的 ABC 写法，将 A2 1 解释为 A2/1。_occurs with illegal ABC like: "A2 1". Now interpreted as A2/1 |
| [L958](../tools/abc/abc2xml.py#L958) | 按单位音长归一化时值。_normalised with unit length |
| [L959](../tools/abc/abc2xml.py#L959) | 将时值分母限制为 64。_limit denominator to 64 |
| [L960](../tools/abc/abc2xml.py#L960) | 将音符时值换算为 num/64。_scale note to num/64 |
| [L961](../tools/abc/abc2xml.py#L961) | 分子 num 最小取 1。_smallest num == 1 |
| [L964](../tools/abc/abc2xml.py#L964) | 一整小节的时值。_duration of one measure |
| [L965](../tools/abc/abc2xml.py#L965) | 此处处理非整小节休止的情况。_not a measure rest |
| [L966](../tools/abc/abc2xml.py#L966) | divisions 表示一个四分音符对应的 XML 时值。_divisions is xml-duration of 1/4 |
| [L967](../tools/abc/abc2xml.py#L967) | 实际推进时间的时值，和弦附属音及倚音为 0。_real duration (will be 0 for chord/grace) |
| [L968](../tools/abc/abc2xml.py#L968) | 将时值乘以四分之一，供 s.typeMap 查表。_scale by 1/4 for s.typeMap |
| [L970](../tools/abc/abc2xml.py#L970) | 检查是否为附点音符。_look for dotted notes |

## L973–L1092

| 行号_Lines | 中文_English |
| --- | --- |
| [L973](../tools/abc/abc2xml.py#L973) | 处理倚音，它也可能是和弦音。_a grace note (and possibly a chord note) |
| [L977](../tools/abc/abc2xml.py#L977) | 倚音不推进实际时间。_no (real) duration for a grace note |
| [L978](../tools/abc/abc2xml.py#L978) | 倚音的记谱时值最长为八分音符。_not longer than 1/8 for a grace note |
| [L979](../tools/abc/abc2xml.py#L979) | 插入 cue 提示音标签。_insert cue tag |
| [L982](../tools/abc/abc2xml.py#L982) | 处理和弦附属音。_a chord note |
| [L985](../tools/abc/abc2xml.py#L985) | 和弦附属音不额外推进时间。_chord notes no real duration |
| [L986](../tools/abc/abc2xml.py#L986) | 取不超过当前值的最接近的合法时值。_take the nearest smaller legal duration |
| [L989](../tools/abc/abc2xml.py#L989) | XML 除了 duration 还需要音符的 type。_xml needs the note type in addition to duration |
| [L990](../tools/abc/abc2xml.py#L990) | ABC 记谱音高由临时变音记号、音名和八度组成。_abc-notated pitch elements (accidental, pitch step, octave) |
| [L991](../tools/abc/abc2xml.py#L991) | XML 中的变音量。_xml alteration |
| [L998](../tools/abc/abc2xml.py#L998) | 从解析标记中提取音高各分量。_get pitch elements from parsed tokens |
| [L1002](../tools/abc/abc2xml.py#L1002) | 删除打击乐音符的变音记号。_erase accidental for percussion notes |
| [L1004](../tools/abc/abc2xml.py#L1004) | 按连音组比例调整音符时值。_modify duration for tuplet notes |
| [L1007](../tools/abc/abc2xml.py#L1007) | 按 MusicXML 要求，dvs 为 0 时不写 duration。_skip when dvs == 0, requirement of musicXML |
| [L1009](../tools/abc/abc2xml.py#L1009) | 用去掉变音量的音高元组查找延音线。_pitch tuple without alteration to check for ties |
| [L1010](../tools/abc/abc2xml.py#L1010) | 检查本叠加声部中该音高是否有未闭合的延音线。_open tie on this pitch tuple in this overlay |
| [L1017](../tools/abc/abc2xml.py#L1017) | 只在出现 %%midi 指令或使用打击乐时添加乐器信息。_only add when %%midi was present or percussion |
| [L1020](../tools/abc/abc2xml.py#L1020) | MIDI 乐器 ID。_instrument id for midi |
| [L1022](../tools/abc/abc2xml.py#L1022) | 保存信息供 mkScorePart 生成乐器列表。_for instrument list in mkScorePart |
| [L1023](../tools/abc/abc2xml.py#L1023) | 写入默认声部，便于后续合并。_default voice, for merging later |
| [L1024](../tools/abc/abc2xml.py#L1024) | 除整小节休止外，写入音符类型。_add note type if not a measure rest |
| [L1025](../tools/abc/abc2xml.py#L1025) | 添加附点。_add dots |
| [L1028](../tools/abc/abc2xml.py#L1028) | 取得当前音符的装饰记号。_get decorations for this note |
| [L1029](../tools/abc/abc2xml.py#L1029) | 仅当音符未从前音延续时添加变音记号。_only add accidental if note not tied |
| [L1036](../tools/abc/abc2xml.py#L1036) | 生成标记连音组起止的记谱元素。_start/stop notation element for tuplets |
| [L1037](../tools/abc/abc2xml.py#L1037) | 为连音组中的音符写入 time-modification 元素。_add time modification element for tuplet notes |
| [L1041](../tools/abc/abc2xml.py#L1041) | 保存所有连音组修饰信息及其对应时值。_remember all tuplet modifiers with corresp. durations |
| [L1042](../tools/abc/abc2xml.py#L1042) | 连音组的最后一个起音之后可能还有同和弦的附属音。_last tuplet note (and possible chord notes there after) |
| [L1043](../tools/abc/abc2xml.py#L1043) | 只在实际推进时间的音符上写记谱标记，即 rdvs &gt; 0。_only insert notation in the real note (rdvs &gt; 0) |
| [L1044](../tools/abc/abc2xml.py#L1044) | 计算或补写 normal-type 元素，结果保存在 s.ntype。_compute and/or add normal-type elements (-&gt; s.ntype) |
| [L1046](../tools/abc/abc2xml.py#L1046) | 遇到非和弦附属音时清空和弦装饰记号缓存。_clear on non chord note |
| [L1050](../tools/abc/abc2xml.py#L1050) | 无符干标记已处理，移除后避免 doNotations 重复处理。_do not handle in doNotations |
| [L1051](../tools/abc/abc2xml.py#L1051) | 在和弦首音上设置无符干标记，供其他和弦音沿用。_set on first chord note |
| [L1055](../tools/abc/abc2xml.py#L1055) | 当前声部所在的谱表编号。_staff number of the current voice |
| [L1057](../tools/abc/abc2xml.py#L1057) | 指法谱未显示符干时也不显示符杠。_no stems -&gt; no beams in a tab staff |
| [L1060](../tools/abc/abc2xml.py#L1060) | 遇到不带歌词的音符时清空状态。_clear on note without lyrics |
| [L1063](../tools/abc/abc2xml.py#L1063) | 计算连音组的 normal-type，仅 Finale 需要。_compute the normal-type of a tuplet (only needed for Finale) |
| [L1064](../tools/abc/abc2xml.py#L1064) | 最后一个计时的连音组音符之后仍可能跟有 rdvs 为 0 的和弦附属音。_the last real tuplet note (chord notes can still follow afterwards with rdvs == 0) |
| [L1066](../tools/abc/abc2xml.py#L1066) | 连音组的常规单位时值。_duration of the normal type |
| [L1067](../tools/abc/abc2xml.py#L1067) | 处理不规则连音组。_irregular tuplet |
| [L1068](../tools/abc/abc2xml.py#L1068) | 在 typeMap 中查找常规单位时值对应的索引。_index in typeMap of normal-type duration |
| [L1070](../tools/abc/abc2xml.py#L1070) | 取得 normal-type 的取值。_the normal-type |
| [L1071](../tools/abc/abc2xml.py#L1071) | 找不到合法的常规音符类型时放弃计算。_give up, no normal type possible |
| [L1072](../tools/abc/abc2xml.py#L1072) | 仅为不规则连音组补写 normal-type。_only add normal-type for irregular tuplets |
| [L1073](../tools/abc/abc2xml.py#L1073) | 给每个时值修饰元素补上 normal-type。_add normal-type to all modifiers |
| [L1075](../tools/abc/abc2xml.py#L1075) | 清空连音组缓存。_reset the tuplet buffer |
| [L1078](../tools/abc/abc2xml.py#L1078) | 收集连奏线终点。_slur ends |
| [L1079](../tools/abc/abc2xml.py#L1079) | 可从和弦首音取得全部和弦音。_all chord notes available in the first note |
| [L1080](../tools/abc/abc2xml.py#L1080) | 当前叠加声部的编号，主声部为 0。_current overlay voice number (0 for the main voice) |
| [L1081](../tools/abc/abc2xml.py#L1081) | 按 (音名, 八度) 列出和弦各音高。_make list of pitches in chord: &#91;(pitch, octave), ..&#93; |
| [L1082](../tools/abc/abc2xml.py#L1082) | 处理仅含一个音的和弦。_chord with one note |
| [L1083](../tools/abc/abc2xml.py#L1083) | 处理常规多音和弦。_normal chord |
| [L1084](../tools/abc/abc2xml.py#L1084) | 遍历未闭合的延音线并清除无效连接。_scan all open ties and delete illegal ones |
| [L1085](../tools/abc/abc2xml.py#L1085) | 跳过属于其他叠加声部的延音线。_tie belongs to different overlay |
| [L1086](../tools/abc/abc2xml.py#L1086) | 和弦中存在与延音线对应的音高元组。_pitch tuple of tie exists in chord |
| [L1087](../tools/abc/abc2xml.py#L1087) | 跳过和弦附属音。_skip chord notes |
| [L1088](../tools/abc/abc2xml.py#L1088) | 跳过正确连接的单音延音线。_skip correct single note tie |
| [L1089](../tools/abc/abc2xml.py#L1089) | 跳过倚音。_skip grace notes |
| [L1091](../tools/abc/abc2xml.py#L1091) | 从待处理的延音线中移除该音符。_remove the note from pending ties |
| [L1092](../tools/abc/abc2xml.py#L1092) | 获取表示播放延音起点的 tie 元素。_get the tie start element |

## L1093–L1359

| 行号_Lines | 中文_English |
| --- | --- |
| [L1093](../tools/abc/abc2xml.py#L1093) | 删除该 tie 起点元素。_delete start tie element |
| [L1094](../tools/abc/abc2xml.py#L1094) | 取得表示谱面延音线起点的 tied 元素。_get the tied start element |
| [L1095](../tools/abc/abc2xml.py#L1095) | 将延音线改写为连奏线。_convert tie into slur |
| [L1098](../tools/abc/abc2xml.py#L1098) | 在当前音符上结束连奏线。_close slur on this note |
| [L1100](../tools/abc/abc2xml.py#L1100) | 检查是否要开始一条新延音线。_start a new tie |
| [L1102](../tools/abc/abc2xml.py#L1102) | 创建所需的 notations 元素。_notation element needed |
| [L1103](../tools/abc/abc2xml.py#L1103) | 正数表示成组震音，负数表示单音震音。_+/- =&gt; tuple tremolo sequence / single note tremolo |
| [L1105](../tools/abc/abc2xml.py#L1105) | 只在震音序列的首音或末音上标注震音。_only add notation at first or last note of a tremolo sequence |
| [L1107](../tools/abc/abc2xml.py#L1107) | type 取 start、stop 或 single，分别表示开始、结束或单音。_type = start, stop or single |
| [L1108](../tools/abc/abc2xml.py#L1108) | 震音斜杠的条数。_the number of bars in a tremolo note |
| [L1112](../tools/abc/abc2xml.py#L1112) | 写入连音组的起止类型。_add tuplet type |
| [L1116](../tools/abc/abc2xml.py#L1116) | 结束延音线。_stop tie |
| [L1117](../tools/abc/abc2xml.py#L1117) | 删除该音高的待连接标记。_remove flag |
| [L1120](../tools/abc/abc2xml.py#L1120) | 开始一条延音线。_start a tie |
| [L1121](../tools/abc/abc2xml.py#L1121) | 保存音高元组，供结束延音线时匹配并沿用同一变音量。_remember pitch tuple to stop tie and apply same alteration |
| [L1125](../tools/abc/abc2xml.py#L1125) | 查找连奏线和装饰记号。_look for slurs and decorations |
| [L1127](../tools/abc/abc2xml.py#L1127) | 收集演奏法记号。_collect articulations |
| [L1128](../tools/abc/abc2xml.py#L1128) | 遍历所有连奏线和装饰记号。_do all slurs and decos |
| [L1129](../tools/abc/abc2xml.py#L1129) | 暂存连奏线，留到末尾的 while 循环创建。_slurs made in while loop at the end |
| [L1137](../tools/abc/abc2xml.py#L1137) | 忽略没有起点的波浪滑音线终点。_stop without previous start |
| [L1142](../tools/abc/abc2xml.py#L1142) | 忽略没有起点的直滑音线终点。_stop without previous start |
| [L1146](../tools/abc/abc2xml.py#L1146) | 只处理音符的演奏法记号，谱表级标注另存于 xmldecos。_do only note articulations and collect staff annotations in xmldecos |
| [L1149](../tools/abc/abc2xml.py#L1149) | 这里仅处理连奏线终点。_these are only slur endings |
| [L1150](../tools/abc/abc2xml.py#L1150) | 依次闭合应在当前音符结束的连奏线。_slurs to be closed on this note |
| [L1151](../tools/abc/abc2xml.py#L1151) | 当前叠加声部已没有待闭合的旧连奏线。_no more open old slurs for this (overlay) voice |
| [L1155](../tools/abc/abc2xml.py#L1155) | 创建从当前音符开始的连奏线。_create slurs beginning on this note |
| [L1163](../tools/abc/abc2xml.py#L1163) | 仅在 notations 非空时写入。_only add notations if not empty |
| [L1190](../tools/abc/abc2xml.py#L1190) | 当前声部属于指法谱。_current voice belongs to a tabStaff |
| [L1191](../tools/abc/abc2xml.py#L1191) | 计算当前音符的 MIDI 编号。_find midi number of current note |
| [L1195](../tools/abc/abc2xml.py#L1195) | 未指定琴弦时自动选弦。_no string annotation: find one |
| [L1197](../tools/abc/abc2xml.py#L1197) | 按音高从高到低遍历空弦的 MIDI 编号。_midi numbers of open strings from high to low |
| [L1198](../tools/abc/abc2xml.py#L1198) | 选择能弹奏此音且空弦音最高的琴弦。_highest open string where this note can be played |
| [L1200](../tools/abc/abc2xml.py#L1200) | 取得弦号。_string number |
| [L1203](../tools/abc/abc2xml.py#L1203) | 没有空闲琴弦时选第一个适用的弦，对应最低品位。_no free string, take the first fit (lowest fret) |
| [L1206](../tools/abc/abc2xml.py#L1206) | 强制使用谱面标注的弦号。_force annotated string number |
| [L1208](../tools/abc/abc2xml.py#L1208) | 计算所选弦的 MIDI 音高，计入变调夹影响。_midi number of allocated string (with capodastro) |
| [L1209](../tools/abc/abc2xml.py#L1209) | 计算相对变调夹的品位。_fret position (respecting capodastro) |
| [L1218](../tools/abc/abc2xml.py#L1218) | 返回谱表级标注。_return staff annotations |
| [L1233](../tools/abc/abc2xml.py#L1233) | 取出歌词音节。_the syllabe |
| [L1234](../tools/abc/abc2xml.py#L1234) | 将前面没有反斜杠转义的波浪号换成空格。_replace &#126; by space when not escaped (preceded by &#92;) |
| [L1235](../tools/abc/abc2xml.py#L1235) | 暂将所有转义字符还原为字符本身。_replace all escaped characters by themselves (for the time being) |
| [L1238](../tools/abc/abc2xml.py#L1238) | 找到前一个歌词延长标记。_identify previous extend |
| [L1242](../tools/abc/abc2xml.py#L1242) | 若下一个音仍需延长，将前一个 stop 改为 continue。_subsequent extend: stop -&gt; continue |
| [L1244](../tools/abc/abc2xml.py#L1244) | 先把当前延长标记设为 stop。_always stop on current extend |
| [L1247](../tools/abc/abc2xml.py#L1247) | 跳过其他歌词元素及错误项。_skip other lyric elements or errors |
| [L1249](../tools/abc/abc2xml.py#L1249) | 保存当前歌词，供下一音延续同一音节。_for extension (melisma) on the next note |
| [L1253](../tools/abc/abc2xml.py#L1253) | 记录倚音组之前或内部是否出现断杠标记。_remember if there was any bbrk in or before a grace sequence |
| [L1284](../tools/abc/abc2xml.py#L1284) | 当前声部的谱表编号。_staff number of the current voice |
| [L1286](../tools/abc/abc2xml.py#L1286) | 尝试展开用户自定义符号。_try to replace user defined symbol |
| [L1290](../tools/abc/abc2xml.py#L1290) | 处理渐强或渐弱的楔形记号。_wedge |
| [L1313](../tools/abc/abc2xml.py#L1313) | 从下一个音符开始连奏线。_start slur on next note |
| [L1314](../tools/abc/abc2xml.py#L1314) | 处理成对的震音序列。_duplet tremolo sequence |
| [L1316](../tools/abc/abc2xml.py#L1316) | 处理单音震音。_single note tremolo |
| [L1317](../tools/abc/abc2xml.py#L1317) | 在小节末闭合未结束的反复跳房子括号。_sluit een open volta aan het eind van de maat |
| [L1318](../tools/abc/abc2xml.py#L1318) | 保留标注，应用到下一个音符。_keep annotation for the next note |
| [L1332](../tools/abc/abc2xml.py#L1332) | n 是 transpose 后给出的带符号数字字符串。_n == signed number string given after transpose |
| [L1335](../tools/abc/abc2xml.py#L1335) | 识别打击乐谱号或新式 perc=on、map=perc 配置。_percussion clef or new style perc=on or map=perc |
| [L1338](../tools/abc/abc2xml.py#L1338) | 去掉打击乐映射参数，以免干扰谱号匹配。_erase the perc= for proper clef matching |
| [L1358](../tools/abc/abc2xml.py#L1358) | 仅实际指定谱号时才更新全局移调量。_only change global tranposition when a clef is really defined |
| [L1359](../tools/abc/abc2xml.py#L1359) | 保存当前 ABC 谱号，供 percmap 映射使用。_keep track of current abc clef (for percmap) |

## L1363–L1681

| 行号_Lines | 中文_English |
| --- | --- |
| [L1363](../tools/abc/abc2xml.py#L1363) | 仅在已定义谱表编号时写入该编号。_only add staff number when defined |
| [L1368](../tools/abc/abc2xml.py#L1368) | 8 表示移动一个八度，15 表示移动两个八度。_8 =&gt; 1 octave, 15 =&gt; 2 octaves |
| [L1369](../tools/abc/abc2xml.py#L1369) | 在输出谱面上标记谱号的八度移位。_transpose print out |
| [L1370](../tools/abc/abc2xml.py#L1370) | 对加减号写法，还需将全部音高移动相应的八度数。_also transpose all pitches with one octave |
| [L1372](../tools/abc/abc2xml.py#L1372) | K: 字段中也可以出现 octave=。_octave= can also be in a K: field |
| [L1375](../tools/abc/abc2xml.py#L1375) | 写入以半音为单位的移调量。_add transposition in semitones |
| [L1390](../tools/abc/abc2xml.py#L1390) | 指法谱不绘制符干。_tab clef without stems |
| [L1391](../tools/abc/abc2xml.py#L1391) | 指法谱采用自然音阶品位。_tab with diatonic fretting |
| [L1394](../tools/abc/abc2xml.py#L1394) | 仅在已定义谱表编号时写入该编号。_only add staff number when defined |
| [L1405](../tools/abc/abc2xml.py#L1405) | 默认按半音排列品位。_chromatic fretting is default |
| [L1406](../tools/abc/abc2xml.py#L1406) | 按 (顺序号, XML 元素) 收集各项属性。_collect xml attribute elements &#91;(order-number, xml-element), ..&#93; |
| [L1407](../tools/abc/abc2xml.py#L1407) | 当前声部所在的谱表编号。_staff number of the current voice |
| [L1409](../tools/abc/abc2xml.py#L1409) | 跳过空字段。_skip empty fields |
| [L1411](../tools/abc/abc2xml.py#L1411) | Div 虽非标准 ABC 字段，仍按字段处理以生成 divisions。_not an abc field, but handled as if |
| [L1415](../tools/abc/abc2xml.py#L1415) | 创建大谱表。_make grand staff |
| [L1428](../tools/abc/abc2xml.py#L1428) | 计算 Z 和 X 休止符的整小节时值，支持 M:2+3/4 之类的加法拍号。_measure duration for Z and X rests (eval allows M:2+3/4) |
| [L1437](../tools/abc/abc2xml.py#L1437) | 此升号顺序等同于 s.sharpness&#91;7:14&#93;。_== s.sharpness &#91;7:14&#93; |
| [L1440](../tools/abc/abc2xml.py#L1440) | 避免将 middle=G 或 m=G 误作临时变音记号。_avoid matching middle=G and m=G |
| [L1443](../tools/abc/abc2xml.py#L1443) | 只取调式名称的前三个字符，忽略大小写。_only first three chars, no case |
| [L1448](../tools/abc/abc2xml.py#L1448) | 使用默认调号。_the default key |
| [L1452](../tools/abc/abc2xml.py#L1452) | 提取明确写出的变音记号列表。_list of explicit alterations |
| [L1453](../tools/abc/abc2xml.py#L1453) | 各项由音名 step 和变音量 alter 组成。_&#91;step, alter&#93; |
| [L1454](../tools/abc/abc2xml.py#L1454) | 修正由当前调号持续生效的变音量。_correct permanent alterations for this key |
| [L1460](../tools/abc/abc2xml.py#L1460) | 跳过变音量为零的音。_skip neutrals |
| [L1461](../tools/abc/abc2xml.py#L1461) | 移除这些条目，防止普通音符上出现多余的还原号。_otherwise you get neutral signs on normal notes |
| [L1466](../tools/abc/abc2xml.py#L1466) | 仅在调号非空时写入。_only key signature if not empty |
| [L1489](../tools/abc/abc2xml.py#L1489) | 将 P: 段落标记临时转换为谱表文字指示。_ad hoc translation of P: into a staff text direction |
| [L1500](../tools/abc/abc2xml.py#L1500) | 按 MusicXML 要求的顺序插入子元素。_insert sub elements in the order required by musicXML |
| [L1502](../tools/abc/abc2xml.py#L1502) | 保持规定的元素顺序。_ordering ! |
| [L1509](../tools/abc/abc2xml.py#L1509) | 当前声部的谱表编号。_staff number of the current voice |
| [L1511](../tools/abc/abc2xml.py#L1511) | 查找 Q: 速度字段中的文字。_look for text in Q: field |
| [L1513](../tools/abc/abc2xml.py#L1513) | 以元素及其子元素为一组，加入 direction-type。_&#91;(element, sub-elements)&#93; will be added as direction-types |
| [L1520](../tools/abc/abc2xml.py#L1520) | 兼容 Q:120 这样的旧式速度写法。_old syntax Q:120 |
| [L1540](../tools/abc/abc2xml.py#L1540) | 先结束当前反复跳房子括号。_first stop a current volta |
| [L1543](../tools/abc/abc2xml.py#L1543) | 结束标记应始终放在右侧小节线上。_stop should always go to a right barline |
| [L1546](../tools/abc/abc2xml.py#L1546) | 上一小节没有右侧小节线，否则括号已在那里结束。_prevmsre has no right barline! (ending would have stopped there) |
| [L1550](../tools/abc/abc2xml.py#L1550) | MusicXML 的反复遍数列表只接受逗号分隔。_MusicXML only accepts comma's |
| [L1552](../tools/abc/abc2xml.py#L1552) | 反复结尾标签采用带引号的字符串。_ending is a quoted string |
| [L1554](../tools/abc/abc2xml.py#L1554) | 选用一个不易与其他编号冲突的数字。_any number that is not likely to occur elsewhere |
| [L1556](../tools/abc/abc2xml.py#L1556) | 谱面显示自定义文字，代替 number 属性中的编号。_text appears in score in stead of number attribute |
| [L1598](../tools/abc/abc2xml.py#L1598) | 标记下一个倚音是否带斜线。_next grace element gets acciatura attribute |
| [L1599](../tools/abc/abc2xml.py#L1599) | 控制是否在小节末闭合反复跳房子括号。_sluit een open volta aan het eind van de maat |
| [L1603](../tools/abc/abc2xml.py#L1603) | 上一小节已指定换行。_there was a line break in the previous measure |
| [L1610](../tools/abc/abc2xml.py#L1610) | abcm2ps 用前导零表示无符干，本工具只支持 !stemless!。_a leading zero was used for stemmless in abcm2ps, we only support !stemless! |
| [L1616](../tools/abc/abc2xml.py#L1616) | 跳过多余的小节线。_skip redundant bar |
| [L1617](../tools/abc/abc2xml.py#L1617) | 处理反复开始记号。_forward repeat |
| [L1620](../tools/abc/abc2xml.py#L1620) | 此处的小节线标记应是反复结尾编号。_bar must be a volta number |
| [L1626](../tools/abc/abc2xml.py#L1626) | 处理反复结束记号。_backward repeat |
| [L1634](../tools/abc/abc2xml.py#L1634) | 普通小节线仅在需要结束反复跳房子括号时才显式写出。_normale barline hoeft niet, behalve om een volta te stoppen |
| [L1645](../tools/abc/abc2xml.py#L1645) | 立即输出谱表级记号，音符级记号留给下一个音符。_output staff decos, postpone note decos to next note |
| [L1651](../tools/abc/abc2xml.py#L1651) | 当前声部的谱表编号。_staff number of the current voice |
| [L1659](../tools/abc/abc2xml.py#L1659) | 此时位于小节开头。_we are at start of measure |
| [L1660](../tools/abc/abc2xml.py#L1660) | 立即输出换行指令。_output linebreak now |
| [L1664](../tools/abc/abc2xml.py#L1664) | 在下一小节开头输出换行指令。_output linebreak at start of next measure |
| [L1673](../tools/abc/abc2xml.py#L1673) | 波浪滑音线的 XML number 属性。_xml number attribute for glissandos |
| [L1674](../tools/abc/abc2xml.py#L1674) | 直滑音线的 XML number 属性。_xml number attribute for slides |
| [L1675](../tools/abc/abc2xml.py#L1675) | 在每个声部开头设定默认单位音长。_set the default unit length at begin of each voice |
| [L1679](../tools/abc/abc2xml.py#L1679) | 当前分谱的 MIDI 通道号、音色编号、音量和声像。_MIDI channel nr, program nr, volume, panning for the current part |
| [L1680](../tools/abc/abc2xml.py#L1680) | 每个新声部开始时重置提示音标记。_reset cue note marker for each new voice |
| [L1681](../tools/abc/abc2xml.py#L1681) | 重置由谱号决定的八度移调量。_reset octave transposition (by clef) |

## L1682–L1858

| 行号_Lines | 中文_English |
| --- | --- |
| [L1682](../tools/abc/abc2xml.py#L1682) | 遇到打击乐谱号时置为 1。_1 if percussion clef encountered |
| [L1683](../tools/abc/abc2xml.py#L1683) | 保存当前 ABC 谱号，供 percmap 映射使用。_current abc clef (for percmap) |
| [L1684](../tools/abc/abc2xml.py#L1684) | 初始化指法谱所需的状态。_for the tab clef |
| [L1685](../tools/abc/abc2xml.py#L1685) | 将琴弦定弦恢复为默认值。_reset string tuning to default |
| [L1687](../tools/abc/abc2xml.py#L1687) | 用叠加声部编号匹配跨越相邻叠加小节的延音线。_overlay voice number to relate ties that extend from one overlayed measure to the next |
| [L1688](../tools/abc/abc2xml.py#L1688) | 当前声部所在的谱表编号。_staff number of the current voice |
| [L1689](../tools/abc/abc2xml.py#L1689) | 先复制属性，避免下行直接修改 attrs。_don't change attrs itself in next line |
| [L1690](../tools/abc/abc2xml.py#L1690) | 在第一行谱表中声明大谱表的谱表总数。_make a grand staff |
| [L1691](../tools/abc/abc2xml.py#L1691) | 从打击乐声部移除调号。_remove key from percussion voice |
| [L1705](../tools/abc/abc2xml.py#L1705) | 若已指定分谱名称，则读取该名称。_part name if present |
| [L1706](../tools/abc/abc2xml.py#L1706) | MuseScore 要求乐器有名称，缺省时填入占位名。_MuseScore needs a name |
| [L1709](../tools/abc/abc2xml.py#L1709) | 将 MIDI 音色编号加一，与 abc2midi 的编号方式兼容。_compatible with abc2midi |
| [L1721](../tools/abc/abc2xml.py#L1721) | 只有指定简称时才添加简称元素。_only add if subname was given |
| [L1737](../tools/abc/abc2xml.py#L1737) | XML 分谱组编号。_xml group number |
| [L1738](../tools/abc/abc2xml.py#L1738) | 分组标记可能是花括号、方括号或 ABC 声部 ID。_brace/bracket or abc_voice_id |
| [L1745](../tools/abc/abc2xml.py#L1745) | 此处 g 表示 ABC 声部 ID。_g = abc_voice_id |
| [L1746](../tools/abc/abc2xml.py#L1746) | 处理 %%score 指令中的错误。_error in %%score |
| [L1752](../tools/abc/abc2xml.py#L1752) | instDir 位于 doFields 中。_instDir -&gt; doFields |
| [L1755](../tools/abc/abc2xml.py#L1755) | 读取 ABC 页面格式参数。_read ABC page formatting constant |
| [L1756](../tools/abc/abc2xml.py#L1756) | 首次调整版式时先载入默认值。_set the default values on first change |
| [L1757](../tools/abc/abc2xml.py#L1757) | 匹配浮点数及后面的单位。_float followed by unit |
| [L1759](../tools/abc/abc2xml.py#L1759) | 省略单位时，unit 为 None。_unit == None when not present |
| [L1761](../tools/abc/abc2xml.py#L1761) | 将 ABC 中的长度值换算成毫米。_convert ABC values to millimeters |
| [L1763](../tools/abc/abc2xml.py#L1763) | 解析 I:percmap 指令的 ABC 音符、显示音名、MIDI 音高和符头参数。_parse I:percmap &lt;abc_note&gt; &lt;step&gt; &lt;MIDI&gt; &lt;notehead&gt; |
| [L1764](../tools/abc/abc2xml.py#L1764) | 根据通用 MIDI 鼓音色名称查找 MIDI 音符编号。_find midi number of GM drum sound name |
| [L1765](../tools/abc/abc2xml.py#L1765) | 将 I:percmap 的音色名称拆成若干部分。_sound name parts (from I:percmap) |
| [L1766](../tools/abc/abc2xml.py#L1766) | 复制乐器列表以筛选候选项。_copy of the instruments |
| [L1767](../tools/abc/abc2xml.py#L1767) | 匹配音色名称的第 ip 部分与 pnm。_part xs&#91;ip&#93; and pnm match |
| [L1768](../tools/abc/abc2xml.py#L1768) | 逐一匹配 percmap 音色名称的所有部分。_match all percmap sound name parts |
| [L1769](../tools/abc/abc2xml.py#L1769) | 筛选出仍然匹配的乐器。_filter instruments |
| [L1770](../tools/abc/abc2xml.py#L1770) | 没有匹配项或只剩一个候选乐器时停止。_no match or one instrument left |
| [L1772](../tools/abc/abc2xml.py#L1772) | 返回首个匹配乐器的 MIDI 编号。_midi number of (first) instrument found |
| [L1773](../tools/abc/abc2xml.py#L1773) | 将 ABC 音符换算为 MIDI 音符编号。_abc note -&gt; midi note number |
| [L1776](../tools/abc/abc2xml.py#L1776) | 依次解析 percmap、ABC 音符、显示音名、MIDI 值和符头。_percmap, abc-note, display-step, midi, note-head |
| [L1783](../tools/abc/abc2xml.py#L1783) | 把 ABC 符头名称转换为 XML 对应写法。_convert abc note head names to xml |
| [L1786](../tools/abc/abc2xml.py#L1786) | 收集所有声部映射指令。_collect all voice mappings |
| [L1788](../tools/abc/abc2xml.py#L1788) | 为当前声部指定新的谱表编号。_set new staff number of the current voice |
| [L1793](../tools/abc/abc2xml.py#L1793) | 当前声部原先所在的谱表编号。_staff number of the current voice |
| [L1794](../tools/abc/abc2xml.py#L1794) | 带正负号时按相对谱表偏移量处理。_relative staff number |
| [L1796](../tools/abc/abc2xml.py#L1796) | 无正负号时按 ABC 谱表的绝对编号处理。_absolute abc staff number |
| [L1797](../tools/abc/abc2xml.py#L1797) | 取编号为 num 的 ABC 谱表中第一个声部的 ID。_vid of (first voice of) abc-staff num |
| [L1799](../tools/abc/abc2xml.py#L1799) | 查找该 ABC 谱表在 XML 中的对应编号。_xml staff number of abc-staff num |
| [L1817](../tools/abc/abc2xml.py#L1817) | 读取通道号和音色编号，缺少通道号时用空字符串。_channel nr or '', program nr |
| [L1818](../tools/abc/abc2xml.py#L1818) | 只读取通道号。_channel nr only |
| [L1820](../tools/abc/abc2xml.py#L1820) | 读取 MIDI 控制器编号和控制值。_controller number, controller value |
| [L1828](../tools/abc/abc2xml.py#L1828) | 这里只查找非打击乐器。_only look for real instruments, no percussion |
| [L1829](../tools/abc/abc2xml.py#L1829) | 通过 doFields 提供的 instChange 处理乐器切换。_instChance -&gt; doFields |
| [L1830](../tools/abc/abc2xml.py#L1830) | 暂存新乐器参数，稍后由 mkNote 写入 s.midiInst。_mknote: new instrument -&gt; s.midiInst |
| [L1831](../tools/abc/abc2xml.py#L1831) | 将 drummap 鼓音映射改写为 percmap 打击乐映射。_translate drummap to percmap |
| [L1837](../tools/abc/abc2xml.py#L1837) | 调用 doFields 中的 addTrans 添加移调信息。_addTrans -&gt; doFields |
| [L1842](../tools/abc/abc2xml.py#L1842) | 默认每个声部对应一个 XML 分谱。_default: each voice becomes an xml part |
| [L1845](../tools/abc/abc2xml.py#L1845) | 仅采用第一条 %%score 或 %%staves 分组指令。_only the first %%score is honoured |
| [L1848](../tools/abc/abc2xml.py#L1848) | 为每个谱表保存一个声部 ID 列表。_&#91;&#91;vid&#93; for each staff&#93; |
| [L1849](../tools/abc/abc2xml.py#L1849) | 记录大谱表内各谱表的 ID，每个谱表以其第一声部的 ID 标识。_&#91;staff-id&#93;, staff-id == &#91;vid&#93;&#91;0&#93; |
| [L1851](../tools/abc/abc2xml.py#L1851) | 筛出全部需要合并的多声部组。_all voice groups |
| [L1852](../tools/abc/abc2xml.py#L1852) | 以组内第一声部 ID 为键记录该组全部待合并声部。_for each voice group: map first voice id -&gt; all merged voice ids |
| [L1854](../tools/abc/abc2xml.py#L1854) | 遍历所有大谱表。_for all grand staves |
| [L1855](../tools/abc/abc2xml.py#L1855) | 跳过只有一个谱表的分谱。_skip single parts |
| [L1857](../tools/abc/abc2xml.py#L1857) | 分配大谱表内的谱表编号。_allocate staff numbers |
| [L1858](../tools/abc/abc2xml.py#L1858) | 将该编号写给此谱表的每个声部。_to all constituant voices |

## L1859–L2099

| 行号_Lines | 中文_English |
| --- | --- |
| [L1859](../tools/abc/abc2xml.py#L1859) | 同时记下大谱表中的谱表总数。_also remember total number of staves |
| [L1860](../tools/abc/abc2xml.py#L1860) | 保存原始分配方案，供 ABC 与 XML 谱表编号转换使用。_keep original allocation for abc -&gt; xml staff map |
| [L1862](../tools/abc/abc2xml.py#L1862) | 分谱 ID 取首个谱表 ID，也就是第一声部的 ID。_part id == first staff id == first voice id |
| [L1867](../tools/abc/abc2xml.py#L1867) | 读取声部名称和映射关系。_get voice names and mappings |
| [L1869](../tools/abc/abc2xml.py#L1869) | vcedef 为空或其首个 pObj 是声部定义。_vcedef == emtpy or first pObj == voice definition |
| [L1870](../tools/abc/abc2xml.py#L1870) | 分谱名称及简称。_part name and abbreviation |
| [L1871](../tools/abc/abc2xml.py#L1871) | 处理没有声部定义的简单 ABC。_simple abc without voice definitions |
| [L1873](../tools/abc/abc2xml.py#L1873) | 处理包含声部定义的 ABC。_abc with voice definitions |
| [L1879](../tools/abc/abc2xml.py#L1879) | 先移走声部名称，避免稍后被误识别为谱号。_clear voice name to avoid false clef matches later on |
| [L1881](../tools/abc/abc2xml.py#L1881) | 遍历 vce 中的行内指令。_all inline statements in vce |
| [L1882](../tools/abc/abc2xml.py#L1882) | 筛出 %%score 和 %%staves 指令。_filter %%score and %%staves |
| [L1886](../tools/abc/abc2xml.py#L1886) | 还原右方括号，转义过程见 splitHeaderVoices。_restore closing brackets (see splitHeaderVoices) |
| [L1887](../tools/abc/abc2xml.py#L1887) | 跳过空字段。_skip empty field |
| [L1910](../tools/abc/abc2xml.py#L1910) | 将分谱映射作为元数据处理。_part maps are treated as meta data |
| [L1911](../tools/abc/abc2xml.py#L1911) | 遵循 --meta 指定的 ABC 字段到 XML 元数据类型的映射。_respect the (user defined --meta) mapping of various ABC fields to XML meta data types |
| [L1913](../tools/abc/abc2xml.py#L1913) | 将同类信息字段以换行符连接。_concatenate multiple info fields with new line as separator |
| [L1919](../tools/abc/abc2xml.py#L1919) | 第一行 T: 写入作品标题 work-title。_the first T: line goes to work-title |
| [L1920](../tools/abc/abc2xml.py#L1920) | 后续 T: 行写入作品编号 work-number。_place subsequent T: lines into work-number |
| [L1928](../tools/abc/abc2xml.py#L1928) | metaTypes 的各项均为 MusicXML 创作者类型。_all metaTypes are MusicXML creator types |
| [L1939](../tools/abc/abc2xml.py#L1939) | 防止自动排版与显式换行相互干扰。_avoids interference of auto-flowing and explicit linebreaks |
| [L1949](../tools/abc/abc2xml.py#L1949) | 未要求默认版式时省略 defaults 元素。_do not output the defaults if none is desired |
| [L1951](../tools/abc/abc2xml.py#L1951) | abcm2ps 缩放比例为 1 时，谱线间距为 6 磅，即约 2.117 毫米。_2.117 = 6pt = space between staff lines for scale = 1.0 in abcm2ps |
| [L1952](../tools/abc/abc2xml.py#L1952) | 以毫米表示谱表高度。_staff height in millimeters |
| [L1953](../tools/abc/abc2xml.py#L1953) | 计算每毫米对应的 MusicXML tenths 单位数。_tenth's per millimeter |
| [L1977](../tools/abc/abc2xml.py#L1977) | 已映射的元数据已在 creator 元素中写出。_mapped meta data has already been output (in creator elements) |
| [L1985](../tools/abc/abc2xml.py#L1985) | 避免误判断杠。_avoid false beam breaks |
| [L1993](../tools/abc/abc2xml.py#L1993) | 在行末插入换行标记。_insert linebreak at EOL |
| [L1994](../tools/abc/abc2xml.py#L1994) | 处理行内字段。_inline field |
| [L1995](../tools/abc/abc2xml.py#L1995) | 若整行仅含行内字段，剩余乐谱正文为空。_empty if line only contains inline fields |
| [L1997](../tools/abc/abc2xml.py#L1997) | 上一声部以左小节线结束，属于双向反复记号。_previous voice ended with a left-bar symbol (double repeat) |
| [L2000](../tools/abc/abc2xml.py#L2000) | 记住两个歌词块之间的音符。_remember notes between lyric blocks |
| [L2001](../tools/abc/abc2xml.py#L2001) | 遍历全部小节。_all measures |
| [L2002](../tools/abc/abc2xml.py#L2002) | 遍历小节中的所有 ABC 元素。_all abc-elements |
| [L2003](../tools/abc/abc2xml.py#L2003) | e.objs 为歌词行列表。_-&gt; e.objs is list of lyric lines |
| [L2004](../tools/abc/abc2xml.py#L2004) | line.objs 为当前歌词行的音节列表。_line.objs is listof syllables |
| [L2005](../tools/abc/abc2xml.py#L2005) | 将每个音节分配给相应的音符。_put all syllables into corresponding notes |
| [L2009](../tools/abc/abc2xml.py#L2009) | 对空声部插入一个后续会被丢弃的行内占位字段。_empty voice, insert an inline field that will be rejected |
| [L2012](../tools/abc/abc2xml.py#L2012) | 插到第一小节的开头。_insert at begin of first measure |
| [L2014](../tools/abc/abc2xml.py#L2014) | 最末小节以左小节线 lbar 结束。_last measure ends with an lbar |
| [L2016](../tools/abc/abc2xml.py#L2016) | 保证 vce 非空，避免访问 vcelyr&#91;0&#93;&#91;0&#93; 时越界。_vce should not become empty (-&gt; exception when taking vcelyr &#91;0&#93;&#91;0&#93;) |
| [L2017](../tools/abc/abc2xml.py#L2017) | 末小节 vce&#91;-1&#93; 中只有 lbar。_lbar was the only element in measure vce&#91;-1&#93; |
| [L2019](../tools/abc/abc2xml.py#L2019) | 取得首小节的第一个元素。_the first element of the first measure |
| [L2020](../tools/abc/abc2xml.py#L2020) | 该元素是声部定义。_is a voice definition |
| [L2022](../tools/abc/abc2xml.py#L2022) | 避免重复读取声部定义。_do not read voicedef twice |
| [L2027](../tools/abc/abc2xml.py#L2027) | 限制错误消息长度，与 markInputline 的显示范围一致。_limit length of error message, compatible with markInputline |
| [L2055](../tools/abc/abc2xml.py#L2055) | 依次取得声部 ID 和该声部的解析树。_voice id, voice parse tree |
| [L2056](../tools/abc/abc2xml.py#L2056) | 分谱名称。_part name |
| [L2057](../tools/abc/abc2xml.py#L2057) | 读取首个声部定义中 V:vid 后面的 ABC 文本，缺省为空。_abc text of first voice definition (after V:vid) or empty |
| [L2058](../tools/abc/abc2xml.py#L2058) | 保证分谱 ID 以字母开头。_let part id start with an alpha |
| [L2059](../tools/abc/abc2xml.py#L2059) | 保存声部 ID 供 mkNote 构造乐器 ID，避免逐层传参。_avoid parameter passing, needed in mkNote for instrument id |
| [L2060](../tools/abc/abc2xml.py#L2060) | 当前声部对应的 XML 分谱 ID。_xml part-id for the current voice |
| [L2061](../tools/abc/abc2xml.py#L2061) | 重置计时位置。_reset time |
| [L2062](../tools/abc/abc2xml.py#L2062) | 重置琴弦查询索引。_reset search index |
| [L2064](../tools/abc/abc2xml.py#L2064) | 文件头中的速度标记仅写入第一份分谱。_header tempo only in first part |
| [L2068](../tools/abc/abc2xml.py#L2068) | 即使整份分谱只有休止符，也保存已指定的非打击乐 MIDI 乐器。_when a part has only rests |
| [L2071](../tools/abc/abc2xml.py#L2071) | 依据 %%score 把分谱合并到相应谱表。_merge parts into staves as indicated by %%score |
| [L2072](../tools/abc/abc2xml.py#L2072) | 合并构成大谱表的各行谱表。_merge grand staves |
| [L2093](../tools/abc/abc2xml.py#L2093) | 求最大公约数。_greatest common divisor |
| [L2098](../tools/abc/abc2xml.py#L2098) | Python 3 写入文件时会自动编码成 UTF-8。_writing to file will auto-encode to utf-8 |
| [L2099](../tools/abc/abc2xml.py#L2099) | Python 2 保留 UTF-8 编码的字节串以供写入文件。_keep the string utf-8 encoded for writing to file |

## L2101–L2234

| 行号_Lines | 中文_English |
| --- | --- |
| [L2101](../tools/abc/abc2xml.py#L2101) | 手动补上 ElementTree 输出中缺少的 XML 声明。_crooked logic of ElementTree lib |
| [L2105](../tools/abc/abc2xml.py#L2105) | 将 XML 数据写入压缩的 .mxl 文件。_write xml data to compressed .mxl file |
| [L2107](../tools/abc/abc2xml.py#L2107) | 使用相对于压缩包根目录的文件名，保留扩展名。_file name with extension, relative to the root within the archive |
| [L2118](../tools/abc/abc2xml.py#L2118) | 当前不再调用此函数，为兼容旧版本保留。_not used, backwards compatibility |
| [L2123](../tools/abc/abc2xml.py#L2123) | 提取输入路径中的文件基本名。_base name of input path is |
| [L2132](../tools/abc/abc2xml.py#L2132) | 与 -o 选项提供的输出路径拼接。_joined with path from -o option |
| [L2137](../tools/abc/abc2xml.py#L2137) | 另外写出一份压缩版本。_also write a compressed version |
| [L2145](../tools/abc/abc2xml.py#L2145) | 注意 Python 2 和 Python 3 的字符串处理差异。_see python2/3 differences |
| [L2162](../tools/abc/abc2xml.py#L2162) | 解析语法只构建一次。_compute grammars only once |
| [L2163](../tools/abc/abc2xml.py#L2163) | MusicXml 实例也只创建一次。_same for instance of MusicXml |
| [L2165](../tools/abc/abc2xml.py#L2165) | 为兼容旧版本而保留的接口，当前不再使用。_not used, backwards compatibility |
| [L2169](../tools/abc/abc2xml.py#L2169) | 此接口由 David Randolph 添加。_added by David Randolph |
| [L2173](../tools/abc/abc2xml.py#L2173) | 曲目之前可以有公共排版指令。_tunes can be preceeded by formatting instructions |
| [L2175](../tools/abc/abc2xml.py#L2175) | 为缺少 X: 的曲目补上默认编号。_tune without X: |
| [L2177](../tools/abc/abc2xml.py#L2177) | 跳过指定曲数后，最多读取 num 首。_skip tunes, then read at most num tunes |
| [L2179](../tools/abc/abc2xml.py#L2179) | 为每首曲子恢复前置的公共指令。_restore preamble before each tune |
| [L2180](../tools/abc/abc2xml.py#L2180) | 将 ABC 曲目文本转换为待写入 XML 的乐谱对象。_convert string abctext -&gt; file pad/fnmNum.xml |
| [L2182](../tools/abc/abc2xml.py#L2182) | 将时值节点保存为列表，以便遍历两次。_need to iterate twice |
| [L2184](../tools/abc/abc2xml.py#L2184) | 求全部时值与 21 的最大公约数，供归约时值单位。_greatest common divisor of all durations |
| [L2189](../tools/abc/abc2xml.py#L2189) | 错误信息已输出，无需重复打印。_output already printed |
| [L2195](../tools/abc/abc2xml.py#L2195) | 主程序入口。_Main Program |
| [L2220](../tools/abc/abc2xml.py#L2220) | 设置页面排版参数。_set page formatting values |
| [L2221](../tools/abc/abc2xml.py#L2221) | 参数顺序为谱线间距、纸高、纸宽及左、右、上、下页边距。_space, page-height, -width, margin-left, -right, -top, -bottom |
| [L2234](../tools/abc/abc2xml.py#L2234) | 表示标准输入。_represents standard input |
