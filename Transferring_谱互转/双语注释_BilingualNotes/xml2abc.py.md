# MusicXML 转 ABC_MusicXML to ABC · xml2abc.py

[目录_Index](README.md) · [原件_Source](../tools/abc/xml2abc.py)

SHA-256 `c96bd73c6bbba77586113307031bb12e19de974dfd02845d0e215f44e969e71a`

## L1–L228

| 行号_Lines | 中文_English |
| --- | --- |
| [L1](../tools/abc/xml2abc.py#L1) | 通过 /usr/bin/env 在当前环境中查找 Python 解释器。_!/usr/bin/env python |
| [L2](../tools/abc/xml2abc.py#L2) | 源文件使用 Latin-1 编码。_coding=latin-1 |
| [L3](../tools/abc/xml2abc.py#L3) | 为与 text2music 保持一致，setKey 已改为忽略调式，只返回调号。_modified setKey to ignore mode and return only key signature for consistency in text2music |
| [L4-L15](../tools/abc/xml2abc.py#L4-L15) | 版权归 W.G. Vree 所有（2012–2018）。贡献者包括 M. Tarenskeen、N. Liberg、Paul Villiger、Janus Meuris、Larry Myerscough、Dick Jackson、Jan Wybren de Jong 和 Mark Zealey。本程序为自由软件，可按自由软件基金会发布的 GNU 较宽松通用公共许可证（LGPL）再分发和修改。发布者希望程序有用，但不提供任何担保，包括对适销性或特定用途适用性的默示担保。详见原文所列 LGPL 链接。_Copyright (C) 2012-2018: W.G. Vree<br>Contributions: M. Tarenskeen, N. Liberg, Paul Villiger, Janus Meuris, Larry Myerscough,<br>Dick Jackson, Jan Wybren de Jong, Mark Zealey.<br><br>This program is free software; you can redistribute it and/or modify it under the terms of the<br>Lesser GNU General Public License as published by the Free Software Foundation;<br><br>This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY;<br>without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.<br>See the Lesser GNU General Public License for more details. &lt;http://www.gnu.org/licenses/lgpl.html&gt;. |
| [L35](../tools/abc/xml2abc.py#L35) | notations 下的记谱符号映射，改编自 EasyABC。_for notations/, modified from EasyABC |
| [L56](../tools/abc/xml2abc.py#L56) | 极短跳音 staccatissimo 映射为 !wedge! 是否准确仍待确认。_not sure whether this is the right translation |
| [L57](../tools/abc/xml2abc.py#L57) | 跳弓 spiccato 映射为 !wedge! 是否准确仍待确认。_not sure whether this is the right translation |
| [L58](../tools/abc/xml2abc.py#L58) | 需实测换气记号是否出现在音符右侧。_this may need to be tested to make sure it appears on the right side of the note |
| [L62](../tools/abc/xml2abc.py#L62) | 对应 direction/direction-type/dynamics 下的力度标记。_for direction/direction-type/dynamics/ |
| [L115](../tools/abc/xml2abc.py#L115) | 乐谱数据的抽象表示。_data abstractions |
| [L121](../tools/abc/xml2abc.py#L121) | 分谱编号。_part number |
| [L122](../tools/abc/xml2abc.py#L122) | 小节编号。_measure number |
| [L123](../tools/abc/xml2abc.py#L123) | 按拍号计算的小节理论时长，以 divisions 为单位。_measure duration (nominal metre value in divisions) |
| [L124](../tools/abc/xml2abc.py#L124) | 每个四分音符包含的 divisions 数。_number of divisions per 1/4 |
| [L125](../tools/abc/xml2abc.py#L125) | 拍号。_meter |
| [L127](../tools/abc/xml2abc.py#L127) | 每小节重置一次。_reset each measure |
| [L128](../tools/abc/xml2abc.py#L128) | 小节的调号、拍号和速度。_measure signatures, tempo |
| [L129](../tools/abc/xml2abc.py#L129) | 左小节线仅在反复开始时保存冒号，其余情况为空。_left barline, but only holds ':' at start of repeat, otherwise empty |
| [L130](../tools/abc/xml2abc.py#L130) | 右小节线。_right barline |
| [L131](../tools/abc/xml2abc.py#L131) | 左侧反复结尾括号的编号。_(left) volta number |
| [L137](../tools/abc/xml2abc.py#L137) | 时间位置，以 XML 的 divisions 为单位。_the time in XML division units |
| [L138](../tools/abc/xml2abc.py#L138) | 音符时值，以 XML 的 divisions 为单位。_duration of a note in XML divisions |
| [L139](../tools/abc/xml2abc.py#L139) | 连音的时值比例，以数对 (num, div) 表示。_time modification for tuplet notes (num, div) |
| [L140](../tools/abc/xml2abc.py#L140) | 连音组的起止标记，可有多个。_start(s) and/or stop(s) of tuplet |
| [L141](../tools/abc/xml2abc.py#L141) | 在音符前输出的 ABC 连音标记。_abc tuplet string to issue before note |
| [L142](../tools/abc/xml2abc.py#L142) | 值为 1 表示有符杠连接。_1 = beamed |
| [L143](../tools/abc/xml2abc.py#L143) | 值为 1 表示装饰小音符。_1 = grace note |
| [L144](../tools/abc/xml2abc.py#L144) | 放在音符或和弦前的 ABC 字符串。_abc string that goes before the note/chord |
| [L145](../tools/abc/xml2abc.py#L145) | 放在音符或和弦后的 ABC 字符串。_the same after the note/chord |
| [L146](../tools/abc/xml2abc.py#L146) | 和弦内的各音。_notes in the chord |
| [L147](../tools/abc/xml2abc.py#L147) | 歌词行号到音节的映射。_{number -&gt; syllabe} |
| [L148](../tools/abc/xml2abc.py#L148) | 弦号和品位。_(string number, fret number) |
| [L149](../tools/abc/xml2abc.py#L149) | 弦号 !string! 和提示性升降号 !courtesy!。_!string!, !courtesy! |
| [L155](../tools/abc/xml2abc.py#L155) | 时间位置，以 XML 的 divisions 为单位。_the time in XML division units |
| [L156](../tools/abc/xml2abc.py#L156) | 音符以外的任意 ABC 字符串。_any abc string that is not a note |
| [L164](../tools/abc/xml2abc.py#L164) | 清零所有计数器。_reset all counters |
| [L171](../tools/abc/xml2abc.py#L171) | 汇总输出所有非零计数。_print summary of all non zero counters |
| [L177](../tools/abc/xml2abc.py#L177) | 此声部未计入任何实际音符。_no real notes counted in this voice |
| [L184](../tools/abc/xml2abc.py#L184) | 当前时间位置。_the current time |
| [L185](../tools/abc/xml2abc.py#L185) | 小节内到达的最晚时间。_maximum time in a measure |
| [L186](../tools/abc/xml2abc.py#L186) | 按小节保存当前分谱的所有声部。_&#91;voices,.. for all measures in a part&#93; |
| [L187](../tools/abc/xml2abc.py#L187) | 按小节保存当前分谱各行的 ABC 歌词和一字多音状态。_&#91;{num: (abc_lyric_string, melis)},.. for all measures in a part&#93; |
| [L188](../tools/abc/xml2abc.py#L188) | 当前分谱使用的全部 XML 声部编号，均为数字。_all used voice id's in a part (xml voice id's == numbers) |
| [L189](../tools/abc/xml2abc.py#L189) | 全局计数器对象。_global counter object |
| [L190](../tools/abc/xml2abc.py#L190) | 跨全部分谱累计的声部数。_the global voice count over all parts |
| [L191](../tools/abc/xml2abc.py#L191) | 最近插入 s.voices 的实际音符记录。_the last real note record inserted in s.voices |
| [L192](../tools/abc/xml2abc.py#L192) | 输出 ABC 时每行最多容纳的小节数。_the max number of bars per line when writing abc |
| [L193](../tools/abc/xml2abc.py#L193) | 输出 ABC 时每行的字符数限制。_the number of chars per line when writing abc |
| [L194](../tools/abc/xml2abc.py#L194) | 任意位置出现反复结尾括号即为真。_true if volta is used somewhere |
| [L195](../tools/abc/xml2abc.py#L195) | 在编号较高的声部隐藏反复结尾括号。_no volta on higher voice numbers |
| [L196](../tools/abc/xml2abc.py#L196) | 兼容 JavaScript 版。_compatibility with javascript version |
| [L201](../tools/abc/xml2abc.py#L201) | 记录各声部最后一个元素的结束时间。_{voice: the end time of the last item in each voice} |
| [L202](../tools/abc/xml2abc.py#L202) | 每个声部对应一列 Note 或 Elem 事件。_{voice: &#91;Note&#124;Elem, ..&#93;} |
| [L203](../tools/abc/xml2abc.py#L203) | 按声部逐音保存歌词行号与音节的映射。_{voice: &#91;{num: syl}, ..&#93;} |
| [L205](../tools/abc/xml2abc.py#L205) | 每个分谱开始时清零计数器。_clear counters once per part |
| [L210](../tools/abc/xml2abc.py#L210) | 错误的 backup 使游标越过小节起点，将其重置为零。_erroneous &lt;backup&gt; element |
| [L216](../tools/abc/xml2abc.py#L216) | 在所有声部插入元素。_insert element in all voices |
| [L218](../tools/abc/xml2abc.py#L218) | 在当前小节的声部 v 起点插入元素。_insert at the start of voice v in the current measure |
| [L220](../tools/abc/xml2abc.py#L220) | 稍后会按时间排序，故将起始时间设为零。_because voice is sorted later |
| [L228](../tools/abc/xml2abc.py#L228) | 补插较早的事件时，声部结束时间不变。_don't update for inserted earlier items |

## L233–L357

| 行号_Lines | 中文_English |
| --- | --- |
| [L233](../tools/abc/xml2abc.py#L233) | 各声部除音符外，还统计指定类型的元素。_count number of certain elements in each voice (in addition to notes) |
| [L235](../tools/abc/xml2abc.py#L235) | 在指定时间点插入元素。_insert element at specified time |
| [L243](../tools/abc/xml2abc.py#L243) | 记住最近的音符或休止符，供稍后处理和弦及装饰音。_remember last note/rest for later modifications (chord, grace) |
| [L244](../tools/abc/xml2abc.py#L244) | 同时计入普通音符和装饰音，排除两种休止符。_real notes and grace notes |
| [L245](../tools/abc/xml2abc.py#L245) | 统计每个声部的实际音符数。_count number of real notes in each voice |
| [L246](../tools/abc/xml2abc.py#L246) | 对每个非装饰音记录歌词。_for every real note |
| [L247](../tools/abc/xml2abc.py#L247) | 即便没有歌词也保留占位。_even when it has no lyrics |
| [L251](../tools/abc/xml2abc.py#L251) | 取上一小节的最后一条记录。_the last record in the last measure |
| [L252](../tools/abc/xml2abc.py#L252) | 第一小节没有前序记录。_no previous records in the first measure |
| [L254](../tools/abc/xml2abc.py#L254) | 读取上一小节的一字多音延续状态。_get melisma of last measure |
| [L256](../tools/abc/xml2abc.py#L256) | 当前声部上一小节的歌词字典。_the previous lyrics dict in this voice |
| [L258](../tools/abc/xml2abc.py#L258) | lyrdict 按行号保存歌词字符串和一字多音状态。_lyrdict = num -&gt; (lyric string, melisma) |
| [L259](../tools/abc/xml2abc.py#L259) | 上一小节没有该声部或该行的歌词。_no previous lyrics in voice or line number |
| [L261](../tools/abc/xml2abc.py#L261) | 此处假定同一和弦的各音紧邻出现。_careful: we assume that chord notes follow immediately |
| [L262](../tools/abc/xml2abc.py#L262) | 将所有装饰记号集中放到和弦前。_put all decorations before chord |
| [L267](../tools/abc/xml2abc.py#L267) | 参数为换行标记和小节数据。_linebreak, measure data |
| [L270](../tools/abc/xml2abc.py#L270) | 在小节内最晚时间点插入小节线。_the time of the bar lines inserted here |
| [L272](../tools/abc/xml2abc.py#L272) | 检查左小节线或左侧反复结尾编号。_if left barline or left volta number |
| [L273](../tools/abc/xml2abc.py#L273) | 取前一条小节线记录。_get the previous barline record |
| [L274](../tools/abc/xml2abc.py#L274) | 第一小节没有可引用的上一小节。_in measure 1 no previous measure is available |
| [L275](../tools/abc/xml2abc.py#L275) | p.str 保存 ABC 小节线字符串。_p.str is the ABC barline string |
| [L276](../tools/abc/xml2abc.py#L276) | 将反复开始标记 m.lline 的冒号追加到小节线。_append begin of repeat, m.lline == ':' |
| [L278](../tools/abc/xml2abc.py#L278) | 只在第 0 个分谱中编号最小的声部添加反复结尾编号。_add volta number only to lowest voice in part 0 |
| [L281](../tools/abc/xml2abc.py#L281) | 新版通过 I:repbra 0 控制反复结尾括号的显示。_new behaviour with I:repbra 0 |
| [L282](../tools/abc/xml2abc.py#L282) | 为所有声部添加反复结尾编号或文字。_add volta number(s) or text to all voices |
| [L283](../tools/abc/xml2abc.py#L283) | 标记已出现反复结尾括号。_signal occurrence of a volta |
| [L284](../tools/abc/xml2abc.py#L284) | 更新上一小节的右小节线。_modify previous right barline |
| [L285](../tools/abc/xml2abc.py#L285) | 新分谱开头若需反复起始线，直接插入。_begin of new part and left repeat bar is required |
| [L288](../tools/abc/xml2abc.py#L288) | 取前一条小节线记录。_get the previous barline record |
| [L290](../tools/abc/xml2abc.py#L290) | 在小节线和反复结尾编号后插入换行符。_insert linebreak char after the barlines+volta |
| [L291](../tools/abc/xml2abc.py#L291) | 将调号等标记插入缓冲区开头。_insert signatures at front of buffer |
| [L293](../tools/abc/xml2abc.py#L293) | 在 maxtime 处插入当前小节线。_insert current barline record at time maxtime |
| [L294](../tools/abc/xml2abc.py#L294) | 整理小节内的事件次序并校准时间。_make all times consistent |
| [L295](../tools/abc/xml2abc.py#L295) | 每个音符记录一份歌词行号到音节的映射。_&#91;{number: sylabe}, .. for all notes&#93; |
| [L296](../tools/abc/xml2abc.py#L296) | 当前声部按行号保存 ABC 歌词和一字多音状态。_{number: (abc_lyric_string, melis)} for this voice |
| [L297](../tools/abc/xml2abc.py#L297) | 本小节出现的歌词行号。_the lyrics numbers in this measure |
| [L298](../tools/abc/xml2abc.py#L298) | 本小节最大的歌词行号。_the highest lyrics number in this measure |
| [L300](../tools/abc/xml2abc.py#L300) | 收集第 i 行歌词的所有音节。_collect the syllabi with number i |
| [L301](../tools/abc/xml2abc.py#L301) | 读取上一小节的一字多音延续状态。_get melisma from last measure |
| [L303](../tools/abc/xml2abc.py#L303) | 本小节按行号保存 ABC 歌词和一字多音状态。_{number: (abc_lyric_string, melis)} for this measure |
| [L310](../tools/abc/xml2abc.py#L310) | 输出分谱 ip 的全部声部。_output all voices of part ip |
| [L311](../tools/abc/xml2abc.py#L311) | 当前分谱的 XML 声部号到 ABC 声部号的映射。_xml voice number -&gt; abc voice number (one part) |
| [L315](../tools/abc/xml2abc.py#L315) | 当前分谱最小的 XML 声部号。_lowest xml voice number of this part |
| [L317](../tools/abc/xml2abc.py#L317) | 此声部未计入任何实际音符。_no real notes counted in this voice |
| [L318](../tools/abc/xml2abc.py#L318) | 跳过空声部。_skip empty voices |
| [L320](../tools/abc/xml2abc.py#L320) | 采用 -d 指定的单位音长。_take the unit length from the -d option |
| [L322](../tools/abc/xml2abc.py#L322) | 为当前声部计算最合适的单位音长。_compute the best unit length for this voice |
| [L323](../tools/abc/xml2abc.py#L323) | 保存该值以便输出谱头。_remember for header output |
| [L324](../tools/abc/xml2abc.py#L324) | 将声部 iv 的音符汇入 vn，各行歌词汇入 vl。_for voice iv: collect all notes to vn and all lyric lines to vl |
| [L332](../tools/abc/xml2abc.py#L332) | 为空缺的小节补上占位。_fill in skipped measures |
| [L335](../tools/abc/xml2abc.py#L335) | 该行歌词开始前须跳过 im 个小节。_must skip im measures |
| [L336](../tools/abc/xml2abc.py#L336) | 在末尾补齐可能没有歌词的小节。_fill up possibly empty lyric measures at the end |
| [L342](../tools/abc/xml2abc.py#L342) | 仅在首声部显示反复结尾括号。_only volta on first voice |
| [L344](../tools/abc/xml2abc.py#L344) | 仅在每个分谱的首声部显示反复结尾括号。_only volta on first voice of each part |
| [L346](../tools/abc/xml2abc.py#L346) | -n 指定的每行字符上限优先于 -b 指定的小节上限。_option -n (max chars per line) overrules -b (max bars per line) |
| [L348](../tools/abc/xml2abc.py#L348) | 每行默认最多 100 个字符。_the default: 100 chars per line |
| [L349](../tools/abc/xml2abc.py#L349) | 累计小节数。_count bars |
| [L350](../tools/abc/xml2abc.py#L350) | 只要还有小节未输出就继续。_while still measures available |
| [L355](../tools/abc/xml2abc.py#L355) | 再加一小节将达到每行字符数上限。_line full (number of chars) |
| [L357](../tools/abc/xml2abc.py#L357) | 本行已达到小节数上限。_line full (number of bars) |

## L361–L550

| 行号_Lines | 中文_English |
| --- | --- |
| [L361](../tools/abc/xml2abc.py#L361) | 输出该行并在末尾注明小节号。_line with barnumer |
| [L362](../tools/abc/xml2abc.py#L362) | 移除已输出的 ib 个小节。_chop ib bars |
| [L363](../tools/abc/xml2abc.py#L363) | 按歌词行号排序后输出。_order the numbered lyric lines for output |
| [L367](../tools/abc/xml2abc.py#L367) | 将 XML 声部号映射到 ABC 声部号。_xml voice number -&gt; abc voice number |
| [L368](../tools/abc/xml2abc.py#L368) | 累计所有分谱的声部数。_count voices over all parts |
| [L369](../tools/abc/xml2abc.py#L369) | 每个分谱结束后重置以下实例变量。_reset the follwing instance vars for each part |
| [L371](../tools/abc/xml2abc.py#L371) | 汇总报告该分谱跳过的项目。_print summary of skipped items in this part |
| [L380](../tools/abc/xml2abc.py#L380) | 存放 ABC 字符串的列表。_list of ABC strings |
| [L383](../tools/abc/xml2abc.py#L383) | 所有 ABC 声部的谱号。_clefs for all abc-voices |
| [L385](../tools/abc/xml2abc.py#L385) | 值为 0 时省略速度字段。_0 -&gt; no tempo field |
| [L386](../tools/abc/xml2abc.py#L386) | 速度标记中的拍值单位。_note type of tempo direction |
| [L387](../tools/abc/xml2abc.py#L387) | 输出路径，未指定时为空。_the output path or none |
| [L388](../tools/abc/xml2abc.py#L388) | ABC 曲目编号。_the abc tune number |
| [L389](../tools/abc/xml2abc.py#L389) | -d 指定的单位音长字段 L: 的分母。_denominator of the unit length (L:) from -d option |
| [L390](../tools/abc/xml2abc.py#L390) | 0 省略 %%MIDI，1 仅输出音色，2 输出全部 %%MIDI 指令。_0 -&gt; no %%MIDI, 1 -&gt; only program, 2 -&gt; all %%MIDI |
| [L391](../tools/abc/xml2abc.py#L391) | 为各声部计算的最佳单位音长。_computed optimal unit length for all voices |
| [L392](../tools/abc/xml2abc.py#L392) | 兼容 JavaScript 版。_compatibility with javascript version |
| [L393](../tools/abc/xml2abc.py#L393) | 将 percmap 转换为 voicemap。_translate percmap to voicemap |
| [L394](../tools/abc/xml2abc.py#L394) | 启用 U:s=!stemless! 无符干简写。_use U:s=!stemless! |
| [L395](../tools/abc/xml2abc.py#L395) | 将符头向左移 3 个单位。_shift note heads 3 units left |
| [L402](../tools/abc/xml2abc.py#L402) | JavaScript 版固定输出 X:1。_always X:1 in javascript version |
| [L415](../tools/abc/xml2abc.py#L415) | 汇集所有 ABC 输出。_collect all ABC output |
| [L417](../tools/abc/xml2abc.py#L417) | stfmap 按分谱、谱表、声部逐层组织。_stfmap = &#91;parts&#93;, part = &#91;staves&#93;, stave = &#91;voices&#93; |
| [L418](../tools/abc/xml2abc.py#L418) | 处理过程中会逐项取走 staffs 的内容。_staffs is consumed |
| [L419](../tools/abc/xml2abc.py#L419) | 用 accVce 收集分谱名，accStf 收集谱表分组。_collect partnames into accVce and staff groups into accStf |
| [L428](../tools/abc/xml2abc.py#L428) | 跳过空分谱。_skip empty part |
| [L429](../tools/abc/xml2abc.py#L429) | 当前分谱的首个声部编号。_the first voice number in this part |
| [L441](../tools/abc/xml2abc.py#L441) | 默认省略速度字段。_default no tempo field |
| [L442](../tools/abc/xml2abc.py#L442) | 找出所有声部中最常见的单位音长。_determine the most frequently occurring unit length over all voices |
| [L446](../tools/abc/xml2abc.py#L446) | 频次相同时按键值排序。_when tie (1) sort on key (0) |
| [L449](../tools/abc/xml2abc.py#L449) | 用 -d 指定的值覆盖默认单位音长。_override default unit length with -d option |
| [L457](../tools/abc/xml2abc.py#L457) | 将 percmap 转换为 voicemap。_translate percmap to voicemap |
| [L460](../tools/abc/xml2abc.py#L460) | 从 ABC 打击乐音符映射到 MIDI 音符。_map of abc percussion notes to midi notes |
| [L469](../tools/abc/xml2abc.py#L469) | 打击乐声部不设调号。_no key for a perc voice |
| [L470](../tools/abc/xml2abc.py#L470) | 设为 -m 2 时，按需输出 XML 中已有且能识别的全部 MIDI 指令。_option -m 2 -&gt; output all recognized midi commands when needed and present in xml |
| [L476](../tools/abc/xml2abc.py#L476) | 音量允许为零。_volume == 0 is possible ... |
| [L479](../tools/abc/xml2abc.py#L479) | 默认仅在 XML 中指定了音色时输出 MIDI 的音色指令。_default -&gt; only output midi program command when present in xml |
| [L481](../tools/abc/xml2abc.py#L481) | 打击乐分谱还要输出通道。_also channel if percussion part |
| [L492](../tools/abc/xml2abc.py#L492) | 声部的单位音长与谱头不同时才单独标出。_only if computed unit length different from header |
| [L495](../tools/abc/xml2abc.py#L495) | 输出指法谱所需的 SVG 内容。_output SVG stuff needed for tablature |
| [L496](../tools/abc/xml2abc.py#L496) | 将符头左移 3 个单位。_shift note heads 3 units left |
| [L499](../tools/abc/xml2abc.py#L499) | 保持与 JavaScript 版兼容。_javascript compatibility |
| [L501](../tools/abc/xml2abc.py#L501) | 保持与 JavaScript 版兼容。_javascript compatibility |
| [L504](../tools/abc/xml2abc.py#L504) | 确定整份 ABC 输出所需的编码。_determine the required encoding of the entire ABC output |
| [L513](../tools/abc/xml2abc.py#L513) | 使用 -o 时写完一个文件就关闭它。_close each file with -o option |
| [L515](../tools/abc/xml2abc.py#L515) | 输出到标准输出时以空行分隔曲目。_add empty line between tunes on stdout |
| [L520](../tools/abc/xml2abc.py#L520) | 辅助函数。_functions |
| [L522](../tools/abc/xml2abc.py#L522) | 将列表 xs 转成 ABC 歌词。_Convert list xs to abc lyrics. |
| [L524](../tools/abc/xml2abc.py#L524) | 本小节没有歌词。_there is no lyrics in this measure |
| [L526](../tools/abc/xml2abc.py#L526) | xs 中每个音符对应一个歌词音节或空字符串。_xs has for every note a lyrics syllabe or an empty string |
| [L527](../tools/abc/xml2abc.py#L527) | 当前音符没有歌词。_note without lyrics |
| [L529](../tools/abc/xml2abc.py#L529) | 用下划线表示延续上一音节。_set melisma |
| [L531](../tools/abc/xml2abc.py#L531) | 用星号跳过当前音符。_skip note |
| [L532](../tools/abc/xml2abc.py#L532) | 未转义的尾部下划线标志新的一字多音开始。_start of new melisma |
| [L533](../tools/abc/xml2abc.py#L533) | 去除下划线并准备更新 melis 状态。_remove and set melis boolean |
| [L534](../tools/abc/xml2abc.py#L534) | 后续空位沿用上一音节。_so next skips will become melisma |
| [L536](../tools/abc/xml2abc.py#L536) | 碰到下一个实际音节即结束延续。_melisma stops on first syllable |
| [L541](../tools/abc/xml2abc.py#L541) | 用最大公约数同时约分 a 和 b。_divide a and b by their greatest common divisor |
| [L548](../tools/abc/xml2abc.py#L548) | 按 L:1/uL 的单位把 MusicXML 时值转为 ABC 音长。_convert an musicXML duration d to abc units with L:1/uL |
| [L550](../tools/abc/xml2abc.py#L550) | 无时值的元素返回空字符串。_when called for elements without duration |

## L551–L753

| 行号_Lines | 中文_English |
| --- | --- |
| [L551](../tools/abc/xml2abc.py#L551) | 单位音长 L 为 1/8 时，uL 为 8。_L=1/8 -&gt; uL = 8 units |
| [L552](../tools/abc/xml2abc.py#L552) | 应用连音组的时值比例。_apply tuplet time modification |
| [L555](../tools/abc/xml2abc.py#L555) | 将分母限制为不超过 64。_limit the denominator to a maximum of 64 |
| [L558](../tools/abc/xml2abc.py#L558) | 检查时值是否仅略大于整数 n。_when just above an integer n |
| [L561](../tools/abc/xml2abc.py#L561) | 将接近 n 的结果舍入到 n。_round to n |
| [L562](../tools/abc/xml2abc.py#L562) | 加入微小偏移以复现 Python 2 的 round 行为。_to get Python2 behaviour of round |
| [L578](../tools/abc/xml2abc.py#L578) | 将 ABC 音符换算成 MIDI 音高。_abc note -&gt; midi pitch |
| [L595](../tools/abc/xml2abc.py#L595) | 单线谱中 XML 的 E 对应 ABC 的 B。_meaning of one line: E (xml) -&gt; B (abc) |
| [L597](../tools/abc/xml2abc.py#L597) | 将低音谱表的位置换算到高音谱表，如 C3 换成 A4。_transpose bass -&gt; treble (C3 -&gt; A4) |
| [L598](../tools/abc/xml2abc.py#L598) | 自然音级移调按加法运算，音名索引对 7 取余。_diatonic transposition == addition modulo 7 |
| [L611](../tools/abc/xml2abc.py#L611) | 旧版 setKey 接受五度数和调式。_def setKey(fifths, mode): |
| [L612](../tools/abc/xml2abc.py#L612) | 旧版按升降号的顺序组织调名查找表。_sharpness = &#91; |
| [L613](../tools/abc/xml2abc.py#L613) | 调名从降 F 到升 B，依五度关系排列。_'Fb', 'Cb', 'Gb', 'Db', 'Ab', 'Eb', 'Bb', 'F', 'C', 'G', 'D', 'A', 'E', 'B', 'F#', 'C#', 'G#', 'D#', 'A#', 'E#', 'B#' |
| [L614](../tools/abc/xml2abc.py#L614) | 调名查找表到此结束。_&#93; |
| [L615](../tools/abc/xml2abc.py#L615) | 用调式缩写查找相对于调名表的起始偏移。_offTab = {'maj': 8, 'ion': 8, 'm': 11, 'min': 11, 'aeo': 11, 'mix': 9, 'dor': 10, 'phr': 12, 'lyd': 7, 'loc': 13, 'non': 8} |
| [L616](../tools/abc/xml2abc.py#L616) | 忽略大小写，只取调式名的前三个字符。_mode = mode.lower()&#91;:3&#93;  # only first three chars, no case |
| [L617](../tools/abc/xml2abc.py#L617) | 将调式偏移加上五度数，按需附上调式后缀。_key = sharpness&#91;offTab&#91;mode&#93; + fifths&#93; + (mode if offTab&#91;mode&#93; != 8 else '') |
| [L618](../tools/abc/xml2abc.py#L618) | 升号出现次序为 F、C、G、D、A、E、B。_accs = &#91;'F', 'C', 'G', 'D', 'A', 'E', 'B'&#93; |
| [L619](../tools/abc/xml2abc.py#L619) | 五度数为零或正数时，按升号方向处理。_if fifths &gt;= 0: |
| [L620](../tools/abc/xml2abc.py#L620) | 取序列前部的音名，分别记为升高一个半音。_msralts = dict(zip(accs&#91;:fifths&#93;, fifths &#42; &#91;1&#93;)) |
| [L621](../tools/abc/xml2abc.py#L621) | 五度数为负数时，按降号方向处理。_else: |
| [L622](../tools/abc/xml2abc.py#L622) | 取序列末尾的音名，分别记为降低一个半音。_msralts = dict(zip(accs&#91;fifths:&#93;, -fifths &#42; &#91;-1&#93;)) |
| [L623](../tools/abc/xml2abc.py#L623) | 返回调名及调号影响的音级变化表。_return key, msralts |
| [L624](../tools/abc/xml2abc.py#L624) | 为兼容 transpose.py，只按调号处理。F 大调与 D 小调的调号相同，均记作 F。_modified to use key signature only (F major and D minor are the same key signature, F) to be compatiable with transpose.py |
| [L632](../tools/abc/xml2abc.py#L632) | 此处忽略调式。_ignore mode |
| [L636](../tools/abc/xml2abc.py#L636) | 处理升号。_sharp |
| [L638](../tools/abc/xml2abc.py#L638) | 处理降号。_flat |
| [L643](../tools/abc/xml2abc.py#L643) | 读取一组嵌套连音。_read one nested tuplet |
| [L647](../tools/abc/xml2abc.py#L647) | 消耗一个起始标记，若仍有起点则递归处理。_do recursive calls when starts remain |
| [L648](../tools/abc/xml2abc.py#L648) | 连音组首音的索引。_index of first tuplet note |
| [L649](../tools/abc/xml2abc.py#L649) | 上层连音在 XML 中的时值比例。_xml time-mod of the higher level |
| [L650](../tools/abc/xml2abc.py#L650) | 当前层连音在 XML 中的时值比例。_xml time-mod of the current level |
| [L651](../tools/abc/xml2abc.py#L651) | 换算出当前层在 ABC 中的连音比例。_abc time mod of this level |
| [L655](../tools/abc/xml2abc.py#L655) | 跳过不参与连音计数的元素。_skip all non tuplet elements |
| [L657](../tools/abc/xml2abc.py#L657) | 此处还要开始一组内层连音。_more nested tuplets to start |
| [L658](../tools/abc/xml2abc.py#L658) | 递归返回后 ix 指向结束音。_ix is on the stop note! |
| [L661](../tools/abc/xml2abc.py#L661) | 累计组内音符数量。_count tuplet elements |
| [L665](../tools/abc/xml2abc.py#L665) | 遇到第一个不属于连音组的音符就停止。_stop on first non tuplet note |
| [L666](../tools/abc/xml2abc.py#L666) | 退回到连音组的最后一个音符。_back to last tuplet note |
| [L670](../tools/abc/xml2abc.py#L670) | 将本层 ABC 连音标记置于内层标记之前。_put abc tuplet notation before the recursive ones |
| [L677](../tools/abc/xml2abc.py#L677) | 返回时 ix 指向连音组的末音。_ix is on the last tuplet note |
| [L680](../tools/abc/xml2abc.py#L680) | 把单声部一小节中的不等时值音对改写为 ABC 长短节奏简记。_introduce broken rhythms (vs: one voice, one measure) |
| [L684](../tools/abc/xml2abc.py#L684) | 依次检查每对相邻音符。_scan all adjacent pairs |
| [L685](../tools/abc/xml2abc.py#L685) | 跳过连音组内、没有时值或未用符杠相连的音对。_skip if note in tuplet or has no duration or outside beam |
| [L691](../tools/abc/xml2abc.py#L691) | 已用短长节奏简记的末音不再参与下一对。_do not chain broken rhythms |
| [L696](../tools/abc/xml2abc.py#L696) | 已用长短节奏简记的末音不再参与下一对。_do not chain broken rhythms |
| [L700](../tools/abc/xml2abc.py#L700) | 处理单个声部某一小节中的 Note 和 Elem 对象。_note/elem objects of one measure in one voice |
| [L702](../tools/abc/xml2abc.py#L702) | 为所有连音组及其嵌套层级设置标记。_set all (nested) tuplet annotations |
| [L705](../tools/abc/xml2abc.py#L705) | 读取一组连音并插入相应标记。_read one tuplet, insert annotation(s) |
| [L710](../tools/abc/xml2abc.py#L710) | 将 XML 时值转成 ABC 音长字符串。_xml -&gt; abc duration string |
| [L714](../tools/abc/xml2abc.py#L714) | 和弦中每个音都有延音线。_all chord notes tied |
| [L715](../tools/abc/xml2abc.py#L715) | 从和弦各音中移除单独的延音线标记。_chord notes without tie |
| [L716](../tools/abc/xml2abc.py#L716) | 为整个和弦只写一条延音线。_one tie for whole chord |
| [L725](../tools/abc/xml2abc.py#L725) | 暂时分离音符末尾的延音线。_split off tie |
| [L726](../tools/abc/xml2abc.py#L726) | 在音长字符串后重新追加延音线。_and put it back again |
| [L738](../tools/abc/xml2abc.py#L738) | 合并字符串后，专门清除重复的踏板指示。_ad hoc: remove multiple pedal directions |
| [L744](../tools/abc/xml2abc.py#L744) | 移除起止标记间没有音符的八度线。_remove empty ottava's |
| [L749](../tools/abc/xml2abc.py#L749) | 按时间顺序排列。_sort on time |
| [L752](../tools/abc/xml2abc.py#L752) | 保存相邻音符之间的休止符位置。_holds rests in between notes |
| [L753](../tools/abc/xml2abc.py#L753) | 逐项处理，形成前后相接的事件序列。_establish sequentiality |

## L755–L906

| 行号_Lines | 中文_English |
| --- | --- |
| [L755](../tools/abc/xml2abc.py#L755) | 用不可见休止符补齐空缺。_fill hole with invisble rest |
| [L759](../tools/abc/xml2abc.py#L759) | 将没有时值的元素移到可插入的时刻。_shift elems without duration to where they fit |
| [L763](../tools/abc/xml2abc.py#L763) | 当前元素与前一元素发生时间重叠。_overlapping element |
| [L765](../tools/abc/xml2abc.py#L765) | 丢弃重叠的休止符。_discard overlapping rest |
| [L766](../tools/abc/xml2abc.py#L766) | 当前音起点不早于前一事件，仍可修正重叠。_we can do something |
| [L767](../tools/abc/xml2abc.py#L767) | 缩短前一个休止符。_shorten rest |
| [L770](../tools/abc/xml2abc.py#L770) | 剩余时长为零，删除该休止符。_nothing left |
| [L772](../tools/abc/xml2abc.py#L772) | 将重叠部分合并为和弦。_make a chord of overlap |
| [L775](../tools/abc/xml2abc.py#L775) | 计算超出和弦末尾的剩余时值。_the remains |
| [L777](../tools/abc/xml2abc.py#L777) | 没有剩余时值就继续处理下一项。_nothing left |
| [L778](../tools/abc/xml2abc.py#L778) | 从当前时刻追加剩余部分。_append remains |
| [L779](../tools/abc/xml2abc.py#L779) | 无法修正重叠时报告并丢弃该音。_give up |
| [L786](../tools/abc/xml2abc.py#L786) | 记下两个音符之间的休止符。_remember rests between notes |
| [L788](../tools/abc/xml2abc.py#L788) | 将后一个音的符杠状态复制给中间的休止符。_copy beam into rests |
| [L791](../tools/abc/xml2abc.py#L791) | 每遇到实际音符就清空暂存的休止符位置。_clear rests on each note |
| [L793](../tools/abc/xml2abc.py#L793) | 小节内既没有事件也没有 forward 时不会调用 incTime，maxtime 保持为零。_when a measure contains no elements and no forwards -&gt; no incTime -&gt; s.maxtime = 0 -&gt; right barline |
| [L794](../tools/abc/xml2abc.py#L794) | addBar 将右小节线放在时刻零，sortMeasure 收到的声部中仅有这一项。_is inserted at time == 0 (in addbar) and is only element in the voice when sortMeasure is called |
| [L801](../tools/abc/xml2abc.py#L801) | 修正部分 XML 软件导出的错误 part-list。_correct part-list (from buggy xml-software) |
| [L802](../tools/abc/xml2abc.py#L802) | 保存修正后的分谱列表。_the corrected part-list |
| [L803](../tools/abc/xml2abc.py#L803) | 以栈记录已开启的分谱组。_stack of opened part-groups |
| [L804](../tools/abc/xml2abc.py#L804) | 补齐缺失的结束标记，处理重复的开始标记。_insert missing stops, delete double starts |
| [L808](../tools/abc/xml2abc.py#L808) | 补插缺失的分组结束标记。_missing stop: insert one |
| [L811](../tools/abc/xml2abc.py#L811) | 正常开启分组。_normal start |
| [L815](../tools/abc/xml2abc.py#L815) | 正常结束分组。_normal stop |
| [L819](../tools/abc/xml2abc.py#L819) | 跳过重复的结束标记。_double stop: skip it |
| [L822](../tools/abc/xml2abc.py#L822) | 在列表末尾为未闭合的组补齐结束标记。_fill missing stops at the end |
| [L827](../tools/abc/xml2abc.py#L827) | 返回本层元素列表和 xs 中未处理的部分。_-&gt; &#91;elems on current level&#93;, rest of xs |
| [L833](../tools/abc/xml2abc.py#L833) | 进入下一层分组。_go one level deeper |
| [L835](../tools/abc/xml2abc.py#L835) | 按组号保存分组数据。_remember groupdata by group number |
| [L836](../tools/abc/xml2abc.py#L836) | 将尚未闭合的组号依次压栈。_make stack of open group numbers |
| [L837](../tools/abc/xml2abc.py#L837) | 递归解析下一层，直至遇到结束标记。_parse one level deeper to next stop |
| [L838](../tools/abc/xml2abc.py#L838) | 继续解析本层余下内容。_parse the rest on this level |
| [L840](../tools/abc/xml2abc.py#L840) | 遇到结束标记时关闭本层并返回分组数据。_stop: close level and return group-data |
| [L841](../tools/abc/xml2abc.py#L841) | 按后进先出顺序取最后开启的组号。_last open group number in stack order |
| [L842](../tools/abc/xml2abc.py#L842) | 检查两个相邻的分组结束标记。_two consequetive stops |
| [L843](../tools/abc/xml2abc.py#L843) | 临时处理结束标记次序颠倒的情况。_in the wrong order (tempory solution) |
| [L844](../tools/abc/xml2abc.py#L844) | 交换两个值，仅适用于两个结束标记。_exchange values    (only works for two stops!!!) |
| [L845](../tools/abc/xml2abc.py#L845) | 将分组数据作为组内最后一个元素返回。_retrieve an return groupdata as last element of the group |
| [L848](../tools/abc/xml2abc.py#L848) | 解析本层尚未处理的元素。_parse remaining elements on current level |
| [L853](../tools/abc/xml2abc.py#L853) | 为多谱表分谱加花括号，并将同一谱表上的声部归组。_put a brace on multistaff part and group voices |
| [L855](../tools/abc/xml2abc.py#L855) | 乐谱中的空分谱。_empty part in the score |
| [L858](../tools/abc/xml2abc.py#L858) | 谱表上只有一个声部。_stave with one voice |
| [L860](../tools/abc/xml2abc.py#L860) | 同一谱表有多个声部，用圆括号归组。_stave with multiple voices |
| [L863](../tools/abc/xml2abc.py#L863) | 删除末尾多余的连接小节线。_no barline at the end |
| [L869](../tools/abc/xml2abc.py#L869) | 用 accVce 收集分谱名，用 accStf 收集 %%score 映射。_collect partnames (accVce) and %%score map (accStf) |
| [L870](../tools/abc/xml2abc.py#L870) | 分谱名称元组包括全称和缩写。_partname-tuple = (part-name, part-abbrev) |
| [L873](../tools/abc/xml2abc.py#L873) | 将组名放在分谱名之前。_put group-name before part-name |
| [L876](../tools/abc/xml2abc.py#L876) | 某些谱只为添加额外名称而给单行谱表建组。_misuse of group just to add extra name to stave |
| [L878](../tools/abc/xml2abc.py#L878) | x&#91;0&#93; 保存分谱名与缩写，x&#91;1&#93;&#91;2:&#93; 保存组名与缩写。_x&#91;0&#93; = partname-tuple, x&#91;1&#93;&#91;2:&#93; = groupname-tuple |
| [L885](../tools/abc/xml2abc.py#L885) | 汇集分谱组内的名称和谱表映射。_collect partnames, scoremap for a part-group |
| [L886](../tools/abc/xml2abc.py#L886) | 依次读取括号样式、是否贯通小节线、组名及缩写。_bracket symbol, continue barline, group-name-tuple |
| [L887](../tools/abc/xml2abc.py#L887) | pbar 表示父组要求贯通小节线。_pbar -&gt; the parent has bar |
| [L894](../tools/abc/xml2abc.py#L894) | 闭合分组前删除末尾多余的连接符。_remove last one before close |
| [L898](../tools/abc/xml2abc.py#L898) | 计算最合适的单位音长。_compute optimal unit length |
| [L900](../tools/abc/xml2abc.py#L900) | 依次尝试 1/4、1/8 和 1/16。_try 1/4, 1/8 and 1/16 |
| [L901](../tools/abc/xml2abc.py#L901) | 统计当前声部所有 ABC 时值字符串的总长度。_total length of abc duration strings in this voice |
| [L902](../tools/abc/xml2abc.py#L902) | 遍历全部小节。_all measures |
| [L903](../tools/abc/xml2abc.py#L903) | 遍历声部 iv 的全部音符。_all notes in voice iv |
| [L905](../tools/abc/xml2abc.py#L905) | 跳过没有实际时值的元素。_no real durations |
| [L906](../tools/abc/xml2abc.py#L906) | 累加时值字符串的长度。_add len of duration string |

## L908–L1085

| 行号_Lines | 中文_English |
| --- | --- |
| [L908](../tools/abc/xml2abc.py#L908) | 保留总字符串最短的方案。_remember the smallest |
| [L917](../tools/abc/xml2abc.py#L917) | 转义歌词中的连字符、空格及下划线。_escape - and space characters |
| [L931](../tools/abc/xml2abc.py#L931) | 取当前小节的音符。_notes of the current measure |
| [L932](../tools/abc/xml2abc.py#L932) | 取当前小节的歌词字典。_lyrics dict of current measure |
| [L933](../tools/abc/xml2abc.py#L933) | 取上一小节的歌词字典。_lyrics dict of previous measure |
| [L934](../tools/abc/xml2abc.py#L934) | 遍历上一小节的所有歌词行号。_all lyric numbers in the previous measure |
| [L935](../tools/abc/xml2abc.py#L935) | 上一音节需要延续，但本小节没有相应歌词行，须补写。_melisma required, but no lyrics present -&gt; make one! |
| [L936](../tools/abc/xml2abc.py#L936) | 为当前小节生成音节延续标记。_get a melisma for the current measure |
| [L938](../tools/abc/xml2abc.py#L938) | 将延续标记写入当前小节的第 n 行歌词。_set melisma as the n-th lyrics of the current measure |
| [L941](../tools/abc/xml2abc.py#L941) | 根据 maat 中的音符生成一字多音延续标记。_get melisma from notes in maat |
| [L943](../tools/abc/xml2abc.py#L943) | 每个可延续的音符对应一个下划线。_every note should get an underscore |
| [L945](../tools/abc/xml2abc.py#L945) | 跳过非音符的 Elem 对象。_skip Elem's |
| [L947](../tools/abc/xml2abc.py#L947) | 跳过装饰音。_skip grace notes |
| [L949](../tools/abc/xml2abc.py#L949) | 遇到第一个休止符就结束歌词延续。_stop on first rest |
| [L1006](../tools/abc/xml2abc.py#L1006) | 参数为 XML 中的谱位音名和八度编号。_xml staff step, xml octave number |
| [L1014](../tools/abc/xml2abc.py#L1014) | 返回不带升降记号的 ABC 音名及八度。_abc pitch == abc note without accidental |
| [L1019](../tools/abc/xml2abc.py#L1019) | 时值必须长于六十四分音符。_duration should be &gt; 1/64 note |
| [L1025](../tools/abc/xml2abc.py#L1025) | MusicXML 解析器。_parser |
| [L1028](../tools/abc/xml2abc.py#L1028) | 指法谱映射中同一音高可使用三种等音拼写。_3 alternative notations of the same note for tablature mapping |
| [L1036](../tools/abc/xml2abc.py#L1036) | 选项包括展开反复、每行字符数、署名过滤级别和反复结尾处理方式。_unfold repeats, number of chars per line, credit filter level, volta option |
| [L1037](../tools/abc/xml2abc.py#L1037) | 按连奏线编号暂存尚未闭合的连奏线。_dict of open slurs keyed by slur number |
| [L1038](../tools/abc/xml2abc.py#L1038) | 按指示类型和编号记录开闭状态及声部或时间，以便配对。_{direction-type + number -&gt; (type, voice &#124; time)} dict for proper closing |
| [L1039](../tools/abc/xml2abc.py#L1039) | 标记是否处于一串装饰音中。_marks a sequence of grace notes |
| [L1040](../tools/abc/xml2abc.py#L1040) | 保存整首乐曲的音乐数据。_global music data abstraction |
| [L1041](../tools/abc/xml2abc.py#L1041) | 启用反复段落展开。_turn unfolding repeats on |
| [L1042](../tools/abc/xml2abc.py#L1042) | 署名文字过滤级别。_credit text filter level |
| [L1043](../tools/abc/xml2abc.py#L1043) | 按分谱保存 ABC 声部编号列表。_&#91;&#91;abc voice numbers&#93; for all parts&#93; |
| [L1044](../tools/abc/xml2abc.py#L1044) | 按 ABC 声部顺序保存 MIDI 设置。_midi-settings for each abc voice, in order |
| [L1045](../tools/abc/xml2abc.py#L1045) | 通过乐器 ID 查询第 10 通道的 MIDI 音高。_inst_id -&gt; midi pitch for channel 10 notes |
| [L1046](../tools/abc/xml2abc.py#L1046) | 用 XML 声部和 ABC 音符查找对应的 MIDI 音符与符头。_(xml voice, abc note) -&gt; (midi note, note head) |
| [L1047](../tools/abc/xml2abc.py#L1047) | 各分谱分别保存乐器 ID 到 MIDI 设置的映射。_&#91;{inst id -&gt; midi-settings} for all parts&#93; |
| [L1048](../tools/abc/xml2abc.py#L1048) | MIDI 通道、音色、音量和声像的默认值。_default midi settings for channel, program, volume, panning |
| [L1049](../tools/abc/xml2abc.py#L1049) | 按不含八度的 XML 音名记录调号规定的升降量。_xml-notenames (without octave) with accidentals from the key |
| [L1050](../tools/abc/xml2abc.py#L1050) | 按 ABC 音名和声部编号记录临时升降量。_abc-notenames (with voice number) with passing accidentals |
| [L1051](../tools/abc/xml2abc.py#L1051) | 从 XML 谱表号查找其 XML 声部号列表。_xml staff number -&gt; &#91;xml voice number&#93; |
| [L1052](../tools/abc/xml2abc.py#L1052) | 从 XML 声部号查找分配给它的谱表号。_xml voice number -&gt; allocated staff number |
| [L1053](../tools/abc/xml2abc.py#L1053) | 按 XML 谱表号保存写入谱头的 ABC 初始谱号。_xml staff number -&gt; abc clef (for header only) |
| [L1054](../tools/abc/xml2abc.py#L1054) | 从 XML 谱表号查找当前 ABC 谱号。_xml staff number -&gt; current abc clef |
| [L1055](../tools/abc/xml2abc.py#L1055) | 按 XML 声部号记录当前符干方向。_xml voice number -&gt; current stem direction |
| [L1056](../tools/abc/xml2abc.py#L1056) | 按 XML 谱表号记录当前谱号对应的八度变化。_xml staff number -&gt; current clef-octave-change |
| [L1057](../tools/abc/xml2abc.py#L1057) | 由 XML 声部号查询当前所在的 XML 谱表号。_xml voice number -&gt; current xml staff number |
| [L1059](../tools/abc/xml2abc.py#L1059) | 禁止生成 $ 换行标记。_generate no linebreaks ($) |
| [L1060](../tools/abc/xml2abc.py#L1060) | 兼容 JavaScript 版。_compatibility with javascript version |
| [L1062](../tools/abc/xml2abc.py#L1062) | 转换 XML 页面格式。_translate xml page format |
| [L1063](../tools/abc/xml2abc.py#L1063) | 用谱号确定打击乐音符在谱表上的位置。_clef determines step on staff (percussion) |
| [L1064](../tools/abc/xml2abc.py#L1064) | 将演奏指示全部归入所在谱表的首声部。_all directions to first voice of staff |
| [L1065](../tools/abc/xml2abc.py#L1065) | 输出踏板指示。_render pedal directions |
| [L1066](../tools/abc/xml2abc.py#L1066) | 转换 stem 符干方向元素。_translate stem elements |
| [L1067](../tools/abc/xml2abc.py#L1067) | 保存踏板指示所属的声部。_voice for pedal directions |
| [L1068](../tools/abc/xml2abc.py#L1068) | 按谱表号记录反复起始小节号和反复文字。_staff number -&gt; &#91;measure number, repeat-text&#93; |
| [L1069](../tools/abc/xml2abc.py#L1069) | 按 ABC 声部号收集指法谱声部的 %%map 指令。_abc voice num -&gt; &#91;%%map ...&#93; for tab voices |
| [L1070](../tools/abc/xml2abc.py#L1070) | 保存 %%map 所需的符头。_noteheads needed for %%map |
| [L1072](../tools/abc/xml2abc.py#L1072) | 在声部 v2 中匹配编号 n 的连奏线，将 ABC 记号放在音符前后。_match slur number n in voice v2, add abc code to before/after |
| [L1074](../tools/abc/xml2abc.py#L1074) | 连奏线的 continue 类型没有对应的 ABC 记号。_slur type continue has no abc equivalent |
| [L1079](../tools/abc/xml2abc.py#L1079) | 两端已配对，接着核对所属声部。_slur complete, now check the voice |
| [L1080](../tools/abc/xml2abc.py#L1080) | 只保留起点和终点属于同一声部的连奏线。_begins and ends in the same voice: keep it |
| [L1081](../tools/abc/xml2abc.py#L1081) | 处理起点在前、终点在后的普通连奏线，排除装饰音连线。_normal slur: start before stop and no grace slur |
| [L1082](../tools/abc/xml2abc.py#L1082) | 保持连奏线标记从左到右的顺序。_keep left-right order! |
| [L1084](../tools/abc/xml2abc.py#L1084) | 跨谱表且起止顺序反转的连奏线暂不处理。_no else: don't bother with reversed stave spanning slurs |
| [L1085](../tools/abc/xml2abc.py#L1085) | 连奏线已结束，从暂存表中移除。_slur finished, remove from stack |

## L1086–L1282

| 行号_Lines | 中文_English |
| --- | --- |
| [L1086](../tools/abc/xml2abc.py#L1086) | 遇到重复定义时保留最后一次。_double definition, keep the last |
| [L1090](../tools/abc/xml2abc.py#L1090) | 暂存尚未配对的连奏线端点。_unmatched slur, put in dict |
| [L1096](../tools/abc/xml2abc.py#L1096) | 将所有装饰记号依次拼接。_just concat all ornaments |
| [L1103](../tools/abc/xml2abc.py#L1103) | ABC 中的这种震音不需要时值修正。_no time modification in ABC |
| [L1104](../tools/abc/xml2abc.py#L1104) | 按 abc2svg 的规则输出震音。_abc2svg version |
| [L1107](../tools/abc/xml2abc.py#L1107) | 按 abc2xml 的规则输出震音。_abc2xml version |
| [L1111](../tools/abc/xml2abc.py#L1111) | 允许一个音有多项指法标注。_handle multiple finger annotations |
| [L1113](../tools/abc/xml2abc.py#L1113) | addChord 将指法标记放在和弦之前。_fingering goes before chord (addChord) |
| [L1121](../tools/abc/xml2abc.py#L1121) | 避免 MuseScore 导出错误造成弦号标记重复。_no double string decos (bug in musescore) |
| [L1127](../tools/abc/xml2abc.py#L1127) | 保持颤音波浪线标记从左到右的顺序。_keep left-right order! |
| [L1132](../tools/abc/xml2abc.py#L1132) | 将 slide 按 glissando 滑音处理。_treat slide as glissando |
| [L1136](../tools/abc/xml2abc.py#L1136) | 保持滑音标记从左到右的顺序。_keep left-right order! |
| [L1141](../tools/abc/xml2abc.py#L1141) | 加上升降量后，半音位置 p 的范围为 −2 至 13。_p in -2 .. 13 |
| [L1143](../tools/abc/xml2abc.py#L1143) | 跨过八度边界时修正八度编号。_octave correction |
| [L1146](../tools/abc/xml2abc.py#L1146) | 将 p 对 12 取余，归入 0 至 11 的范围。_remap p into 0..11 |
| [L1147](../tools/abc/xml2abc.py#L1147) | 取音符 nt 经计算或原谱标注的弦号与品位。_the computed/annotated allocation of nt |
| [L1148](../tools/abc/xml2abc.py#L1148) | 允许同一音高分配到四根弦上。_support same note on 4 strings |
| [L1149](../tools/abc/xml2abc.py#L1149) | 依次尝试同音高的其他拼写。_get alternative representation of same note |
| [L1152](../tools/abc/xml2abc.py#L1152) | 等音拼写跨到相邻八度，需修正八度编号。_because in adjacent octave |
| [L1156](../tools/abc/xml2abc.py#L1156) | 第四根弦没有可用拼写时，以第 9 八度作应急标记。_emergency notation for 4th string case |
| [L1158](../tools/abc/xml2abc.py#L1158) | 查询 nt 当前分配的弦号和品位。_the current allocation of nt |
| [L1160](../tools/abc/xml2abc.py#L1160) | 此音名尚未分配，可直接使用。_note not yet allocated |
| [L1162](../tools/abc/xml2abc.py#L1162) | 弦号相同，复用已有分配。_use present allocation |
| [L1163](../tools/abc/xml2abc.py#L1163) | 需要新的分配，但可用拼写已耗尽。_new allocaion needed but none is free |
| [L1167](../tools/abc/xml2abc.py#L1167) | 用声部和音名索引指法谱中的弦号与品位。_for tablature map (voice, note) -&gt; (string, fret) |
| [L1168](../tools/abc/xml2abc.py#L1168) | ABC 始终按 C 调写出，并保留 MIDI 音高的升降变化。_ABC code always in key C (with midi pitch alterations) |
| [L1170](../tools/abc/xml2abc.py#L1170) | 将音名和八度转换为 ABC 记法。_pitch, octave -&gt; abc notation |
| [L1180](../tools/abc/xml2abc.py#L1180) | 减去 clef-octave-change 指定的八度变化。_minus clef-octave-change value |
| [L1181](../tools/abc/xml2abc.py#L1181) | 读取谱面实际标出的临时升降记号。_should be the notated accidental |
| [L1182](../tools/abc/xml2abc.py#L1182) | 读取用于 MIDI 播放的音高升降量。_pitch alteration (midi) |
| [L1184](../tools/abc/xml2abc.py#L1184) | 存在指法谱分配时说明已通过 -t 启用 s.tstep。_implies s.tstep is true (options.t was given) |
| [L1190](../tools/abc/xml2abc.py#L1190) | 音符未指定升降量而调号要求变化时，应写还原号。_no alt but key implies alt -&gt; natural!! |
| [L1192](../tools/abc/xml2abc.py#L1192) | 前音有临时升降而当前音未指定升降量时，应还原。_no alt but previous note had one -&gt; natural!! |
| [L1194](../tools/abc/xml2abc.py#L1194) | 谱面和音高都没有升降变化，直接返回音名。_no acc, no alt |
| [L1196](../tools/abc/xml2abc.py#L1196) | 此处优先采用谱面标出的临时升降记号。_acc takes precedence over the pitch here! |
| [L1197](../tools/abc/xml2abc.py#L1197) | 检查是否确实需要补写临时升降记号。_now see if we really must add an accidental |
| [L1199](../tools/abc/xml2abc.py#L1199) | 当前声部先前已改变过这个音的升降状态。_the note in this voice has been altered before |
| [L1201](../tools/abc/xml2abc.py#L1201) | 升降量未变，省略重复记号。_alteration still the same |
| [L1203](../tools/abc/xml2abc.py#L1203) | 调号已包含该变化，无需再写。_alteration implied by the key |
| [L1205](../tools/abc/xml2abc.py#L1205) | XML 分开记录谱面延音线与播放延音，须同时检查。_in xml we have separate notated ties and playback ties |
| [L1207](../tools/abc/xml2abc.py#L1207) | 延音线的后续音不补写升降记号。_don't alter tied notes |
| [L1211](../tools/abc/xml2abc.py#L1211) | 最后在音名前添加升降或还原记号。_and finally ... prepend the accidental |
| [L1214](../tools/abc/xml2abc.py#L1214) | 解析 MusicXML 的 note 元素。_parse a musicXML note tag |
| [L1218](../tools/abc/xml2abc.py#L1218) | 以谱表号为声部号增加偏移，修正 Sibelius 的编号冲突。_repair bug in Sibelius |
| [L1231](../tools/abc/xml2abc.py#L1231) | 暂存音符或和弦之前及之后的 ABC 字符串。_strings with ABC stuff that goes before or after a note/chord |
| [L1232](../tools/abc/xml2abc.py#L1232) | 开启一组装饰音。_open a grace sequence |
| [L1236](../tools/abc/xml2abc.py#L1236) | 以斜线标出短倚音。_acciaccatura |
| [L1238](../tools/abc/xml2abc.py#L1238) | 结束当前装饰音组。_close the grace sequence |
| [L1240](../tools/abc/xml2abc.py#L1240) | 将装饰音组的右括号追加到上一音符的 after 字段。_close grace on lastenote.after |
| [L1246](../tools/abc/xml2abc.py#L1246) | 将占用时值的隐藏音符改成不可见休止符。_turn invisible notes (that advance the time) into invisible rests |
| [L1248](../tools/abc/xml2abc.py#L1248) | 当前元素不是休止符，却没有完整的音高信息。_not a rest and no pitch |
| [L1249](../tools/abc/xml2abc.py#L1249) | 统计缺失音高的音符数。_count unpitched notes |
| [L1250](../tools/abc/xml2abc.py#L1250) | 暂用 E5 代替缺失音高，这一取值仍待确认。_make it an E5 ?? |
| [L1252](../tools/abc/xml2abc.py#L1252) | 读取 notations 并添加装饰记号。_add ornaments |
| [L1255](../tools/abc/xml2abc.py#L1255) | 休止符前不添加 !stemless! 无符干标记。_no !stemless! before rest |
| [L1267](../tools/abc/xml2abc.py#L1267) | 读取当前声部所在谱表的谱号。_the current clef for this voice |
| [L1268](../tools/abc/xml2abc.py#L1268) | 将音符位置换算为与谱号无关的谱位。_(clef independent) step value of note on the staff |
| [L1272](../tools/abc/xml2abc.py#L1272) | 为适配 percmap，将 XML 符头名称中的空格改为连字符。_replace spaces in xml notehead names for percmap |
| [L1281](../tools/abc/xml2abc.py#L1281) | 保存打击乐映射所需的谱位、MIDI 音高和符头。_keep data for percussion map |
| [L1282](../tools/abc/xml2abc.py#L1282) | 同时读取 XML 中分开记录的谱面延音线与播放延音。_in xml we have separate notated ties and playback ties |

## L1283–L1490

| 行号_Lines | 中文_English |
| --- | --- |
| [L1283](../tools/abc/xml2abc.py#L1283) | 一个音可同时结束前一条延音线并开启下一条。_n can have stop and start tie |
| [L1289](../tools/abc/xml2abc.py#L1289) | 兼容 Sibelius 带有 verse 前缀的歌词编号。_also do Sibelius numbers |
| [L1291](../tools/abc/xml2abc.py#L1291) | 修正 Sibelius 输出的零号歌词，接续上一行编号。_and correct Sibelius bugs |
| [L1304](../tools/abc/xml2abc.py#L1304) | 该音符需要移到另一行谱表。_the note should go to another staff |
| [L1305](../tools/abc/xml2abc.py#L1305) | 计算目标谱表相对当前谱表的行数偏移。_relative new staff number |
| [L1306](../tools/abc/xml2abc.py#L1306) | 记录这个声部新所在的谱表。_remember the new staff for this voice |
| [L1307](../tools/abc/xml2abc.py#L1307) | 在音符前插入跨谱表移动指令。_insert a move before the note |
| [L1309](../tools/abc/xml2abc.py#L1309) | s.msc.lastnote 指向上方刚插入的实际音符或和弦。_s.msc.lastnote points to the last real note/chord inserted above |
| [L1311](../tools/abc/xml2abc.py#L1311) | 为连奏线的起止标记配对。_match slur definitions |
| [L1313](../tools/abc/xml2abc.py#L1313) | 解析 MusicXML 的 attributes 元素。_parse a musicXML attribute tag |
| [L1328](../tools/abc/xml2abc.py#L1328) | 读取移调乐器的半音移调量。_for transposing instrument |
| [L1330](../tools/abc/xml2abc.py#L1330) | 检查是否为第一小节开头的属性。_first attributes in first measure |
| [L1334](../tools/abc/xml2abc.py#L1334) | 首小节的调号可写入谱头，移调乐器或打击乐分谱除外。_first measure -&gt; header, if not transposing instrument or percussion part! |
| [L1336](../tools/abc/xml2abc.py#L1336) | 其他调号写入相应声部。_otherwise -&gt; voice |
| [L1342](../tools/abc/xml2abc.py#L1342) | 首小节的拍号写入谱头。_first measure -&gt; header |
| [L1344](../tools/abc/xml2abc.py#L1344) | 后续拍号变化写入声部。_otherwise -&gt; voice |
| [L1346](../tools/abc/xml2abc.py#L1346) | 以 XML 的 divisions 为单位计算小节时长。_duration of measure in xml-divisions |
| [L1348](../tools/abc/xml2abc.py#L1348) | 读取谱表编号。_staff number |
| [L1349](../tools/abc/xml2abc.py#L1349) | 取谱表 n 上的全部声部。_all voices of staff n |
| [L1352](../tools/abc/xml2abc.py#L1352) | 为每个谱表记录反复起始小节号和文字。_remember start measure number and text voor each staff |
| [L1354](../tools/abc/xml2abc.py#L1354) | 为所有声部插入反复占位，遇到结束标记时再更新。_insert repeat into all voices, value will be overwritten at stop |
| [L1356](../tools/abc/xml2abc.py#L1356) | 计算谱表 n 上的反复小节数。_calculate repeat measure count for this staff n |
| [L1363](../tools/abc/xml2abc.py#L1363) | 以最终生成的字符串替换反复占位。_overwrite repeat with final string |
| [L1365](../tools/abc/xml2abc.py#L1365) | 从待处理列表移除已结束的反复。_remove closed repeats |
| [L1368](../tools/abc/xml2abc.py#L1368) | 额外移调 toct 个八度，每八度 12 个半音。_extra transposition of toct octaves |
| [L1369](../tools/abc/xml2abc.py#L1369) | 一个分谱可以包含多行谱表。_a part can have multiple staves |
| [L1370](../tools/abc/xml2abc.py#L1370) | 读取该谱号在分谱内对应的谱表号。_local staff number for this clef |
| [L1378](../tools/abc/xml2abc.py#L1378) | 将 XML 播放音高换算成 ABC 记谱音高。_xml playback pitch -&gt; abc notation pitch |
| [L1387](../tools/abc/xml2abc.py#L1387) | 保存指法谱所用的谱线数。_remember for tab staves |
| [L1395](../tools/abc/xml2abc.py#L1395) | 跟踪当前谱号，供 percmap 使用。_keep track of current clef (for percmap) |
| [L1397](../tools/abc/xml2abc.py#L1397) | 初始谱号写入谱头并在那里分配到各声部。_clef goes to header (where it is mapped to voices) |
| [L1399](../tools/abc/xml2abc.py#L1399) | 将换谱号指令应用到谱表 n 上的全部声部。_clef change to all voices of staff n |
| [L1401](../tools/abc/xml2abc.py#L1401) | 该声部当前已离开原属谱表 n。_voice is not at its home staff n |
| [L1403](../tools/abc/xml2abc.py#L1403) | 在小节起点将声部送回原属谱表。_reset current staff at start of measure to home position |
| [L1408](../tools/abc/xml2abc.py#L1408) | 读取演奏指示所属的谱表。_directions belong to a staff |
| [L1409](../tools/abc/xml2abc.py#L1409) | 查询这行谱表的全部声部。_voices in this staff |
| [L1410](../tools/abc/xml2abc.py#L1410) | 默认将演奏指示交给该谱表的首声部。_directions to first voice of staff |
| [L1412](../tools/abc/xml2abc.py#L1412) | 启用 --v1 时直接采用首声部。_option --v1 |
| [L1413](../tools/abc/xml2abc.py#L1413) | 否则查找下一个音符的所属声部。_or to the voice of the next note |
| [L1417](../tools/abc/xml2abc.py#L1417) | 用谱表号偏移修正 Sibelius 的声部编号冲突。_repair bug in Sibelius |
| [L1418](../tools/abc/xml2abc.py#L1418) | 使用解析器自行计算的谱表分配。_use our own staff allocation |
| [L1419](../tools/abc/xml2abc.py#L1419) | 返回谱表号、下一音符的声部号和谱表首声部号。_voice of next note, first voice of staff |
| [L1422](../tools/abc/xml2abc.py#L1422) | 没有找到后续音符时回退到首声部 v1。_no note found, fall back to v1 |
| [L1424](../tools/abc/xml2abc.py#L1424) | 解析 MusicXML 的 direction 演奏指示。_parse a musicXML direction tag |
| [L1429](../tools/abc/xml2abc.py#L1429) | 八度线作用于该谱表的所有声部。_ottava's go to all voices of staff |
| [L1431](../tools/abc/xml2abc.py#L1431) | 在遇到指示的时间位置插入标记。_insert at time of encounter |
| [L1439](../tools/abc/xml2abc.py#L1439) | 用指示类型和编号生成匹配结束标记的键。_key to match the closing direction |
| [L1440](../tools/abc/xml2abc.py#L1440) | 处理演奏指示的起点。_opening the direction |
| [L1442](../tools/abc/xml2abc.py#L1442) | 对应的结束标记已先行出现。_closing direction already encountered |
| [L1450](../tools/abc/xml2abc.py#L1450) | 遇到重开标记时记住新声部和类型，供之后配对。_remember voice and type for closing |
| [L1452](../tools/abc/xml2abc.py#L1452) | 保存开启时的声部和类型，供结束标记匹配。_remember voice and type for closing |
| [L1454](../tools/abc/xml2abc.py#L1454) | 找到配对的演奏指示起点。_matching open direction found |
| [L1456](../tools/abc/xml2abc.py#L1456) | 将结束标记写回起始标记所属的同一声部。_into the same voice |
| [L1463](../tools/abc/xml2abc.py#L1463) | 先遇到结束标记，后遇到起始标记。_closing direction found before opening |
| [L1465](../tools/abc/xml2abc.py#L1465) | 暂存结束时间，找到起始标记后再生成代码。_delay code generation until opening found |
| [L1473](../tools/abc/xml2abc.py#L1473) | 保存 sound 中的 dacapo、dalsegno 等跳转指示。_for jump sound elements: dacapo, dalsegno and family |
| [L1476](../tools/abc/xml2abc.py#L1476) | sound 可携带多种播放属性。_there are many possible attributes for sound |
| [L1484](../tools/abc/xml2abc.py#L1484) | 将指示分配给匹配乐器 ID 的具体声部。_direction for the indentified voice, not the staff |
| [L1488](../tools/abc/xml2abc.py#L1488) | 查找 tempo 速度属性。_look for tempo attribute |
| [L1490](../tools/abc/xml2abc.py#L1490) | 假定速度是数值，取整后准备写入首声部。_hope it is a number and insert in voice 1 |

## L1491–L1716

| 行号_Lines | 中文_English |
| --- | --- |
| [L1491](../tools/abc/xml2abc.py#L1491) | sound 元素的速度始终以四分音符为单位。_always 1/4 for sound elements! |
| [L1508](../tools/abc/xml2abc.py#L1508) | 从每分钟拍数文本中提取数值。_look for a number |
| [L1510](../tools/abc/xml2abc.py#L1510) | 用节拍器标记覆盖同一指示的 sound 速度值。_overwrites the value set by the sound element of this direction |
| [L1514](../tools/abc/xml2abc.py#L1514) | 插入文字注释。_insert text annotations |
| [L1516](../tools/abc/xml2abc.py#L1516) | 将排练标记按文字注释处理。_treat rehearsal mark as text annotation |
| [L1518](../tools/abc/xml2abc.py#L1518) | 同一指示含 sound 跳转属性时忽略附带文字。_ignore the words when a jump sound element is present in this direction |
| [L1519](../tools/abc/xml2abc.py#L1519) | 将跳转记号写入声部。_to voice |
| [L1528](../tools/abc/xml2abc.py#L1528) | 将力度记号写入声部。_to voice |
| [L1535](../tools/abc/xml2abc.py#L1535) | 暂按八度移位处理，假定 size 为 8。_assume size == 8 for the time being |
| [L1544](../tools/abc/xml2abc.py#L1544) | 假定速度可解析为数值，准备写入首声部。_hope it is a number and insert in voice 1 |
| [L1545](../tools/abc/xml2abc.py#L1545) | 第一小节开头的速度写入谱头。_first measure -&gt; header |
| [L1549](../tools/abc/xml2abc.py#L1549) | 其他位置的速度写入首声部。_otherwise -&gt; 1st voice |
| [L1551](../tools/abc/xml2abc.py#L1551) | 在速度标记之后向声部写入文字。_to voice, but after tempo |
| [L1553](../tools/abc/xml2abc.py#L1553) | 解析 MusicXML 的 harmony 和声元素。_parse a musicXMl harmony tag |
| [L1565](../tools/abc/xml2abc.py#L1565) | XML 和弦名用连字符连接三和弦名与修饰成分。_xml chord names: &lt;triad name&gt;-&lt;modification&gt; |
| [L1569](../tools/abc/xml2abc.py#L1569) | 将挂留和弦后缀 sus 移到末尾。_sus-suffix goes to the end |
| [L1573](../tools/abc/xml2abc.py#L1573) | 追加和弦各音级的升降变化。_chord alterations |
| [L1579](../tools/abc/xml2abc.py#L1579) | 返回值 0 表示无反复，1 表示反复开始，2 表示反复结束。_0 = no repeat, 1 = begin repeat, 2 = end repeat |
| [L1583](../tools/abc/xml2abc.py#L1583) | 展开反复时直接返回反复状态，省略小节线转换。_unfold repeat, don't translate barlines |
| [L1585](../tools/abc/xml2abc.py#L1585) | 小节线默认位于右侧。_right is the default |
| [L1586](../tools/abc/xml2abc.py#L1586) | 只修改右侧小节线的样式。_only change style for the right side |
| [L1592](../tools/abc/xml2abc.py#L1592) | 检测到反复记号。_repeat found |
| [L1596](../tools/abc/xml2abc.py#L1596) | 用反复终止线覆盖原小节线样式。_override barline style |
| [L1602](../tools/abc/xml2abc.py#L1602) | 反复结尾编号应为逗号分隔的整数列表。_should be a list of integers |
| [L1604](../tools/abc/xml2abc.py#L1604) | 非法 MusicXML 编号加引号作为文字保留。_illegal musicXML |
| [L1605](../tools/abc/xml2abc.py#L1605) | 假定反复结尾括号总是从小节开头开始。_assume a start is always at the beginning of a measure |
| [L1606](../tools/abc/xml2abc.py#L1606) | ABC 中 stop 与 discontinue 是否等价仍待确认。_stop and discontinue the same  in ABC ? |
| [L1607](../tools/abc/xml2abc.py#L1607) | 暂用 ABC 双小节线 &#124;&#124; 在普通小节线处结束括号，仍待确认。_to stop on a normal barline use &#124;&#124; in ABC ? |
| [L1610](../tools/abc/xml2abc.py#L1610) | 根据 print 元素指定的小节位置插入换行。_print element, measure number -&gt; insert a line break |
| [L1613](../tools/abc/xml2abc.py#L1613) | 用 $ 表示换行。_a line break |
| [L1615](../tools/abc/xml2abc.py#L1615) | 将 XML 中由起止事件描述的分谱列表重建为树状结构。_translate the start/stop-event-based xml-partlist into proper tree |
| [L1621](../tools/abc/xml2abc.py#L1621) | 当前只转换正面声像，后方声像的映射仍可改进。_would be better to map behind-pannings |
| [L1622](../tools/abc/xml2abc.py#L1622) | 将 XML 的 −90 至 +90 度声像换算到 MIDI 的 0 至 127。_xml between -90 and +90 |
| [L1623](../tools/abc/xml2abc.py#L1623) | 将 XML 音量 100 映射为 MIDI 音量 127。_volume 100 -&gt; midi 127 |
| [L1626](../tools/abc/xml2abc.py#L1626) | 保存 MIDI 第 10 通道各打击乐器对应的音高。_store midi-pitch for channel 10 notes |
| [L1628](../tools/abc/xml2abc.py#L1628) | 分谱列表由一组分组元素组成。_partlist  = &#91;groupelem&#93; |
| [L1629](../tools/abc/xml2abc.py#L1629) | 每个分组元素可以是分谱名，也可以是嵌套分组。_groupelem = partname &#124; grouplist |
| [L1630](../tools/abc/xml2abc.py#L1630) | 分组列表包含各成员元素，并以本组属性收尾。_grouplist = &#91;groupelem, ..., groupdata&#93; |
| [L1631](../tools/abc/xml2abc.py#L1631) | 分组属性依次为括号样式、小节线贯通方式、组名和缩写。_groupdata = &#91;group-symbol, group-barline, group-name, group-abbrev&#93; |
| [L1635](../tools/abc/xml2abc.py#L1635) | y 是署名过滤级别，数值越大过滤掉的内容越少。_y == filter level, higher filters less |
| [L1637](../tools/abc/xml2abc.py#L1637) | 跳过重复的署名行。_skip redundant credit lines |
| [L1639](../tools/abc/xml2abc.py#L1639) | 署名文字已包含在作品或乐章标题中，可直接略去。_sure skip |
| [L1641](../tools/abc/xml2abc.py#L1641) | 与词曲作者信息重复的署名行通常可以省略。_almost sure skip |
| [L1643](../tools/abc/xml2abc.py#L1643) | 含有标题就整行略去，可能误删其他文字。_may skip too much |
| [L1645](../tools/abc/xml2abc.py#L1645) | 含词曲作者姓名就整行略去，过滤范围过宽。_skips too much |
| [L1647](../tools/abc/xml2abc.py#L1647) | 跳过仅含数字和标点的行。_line only contains numbers and punctuation |
| [L1650](../tools/abc/xml2abc.py#L1650) | 默认只在没有标题时保留署名文字。_default: only credit when no title set |
| [L1687](../tools/abc/xml2abc.py#L1687) | 未启用 -pf 页面格式选项时直接返回。_return if -pf option absent |
| [L1691](../tools/abc/xml2abc.py#L1691) | 毫米值表示谱表高度。_mills == staff height (mm) |
| [L1692](../tools/abc/xml2abc.py#L1692) | 用十分之一线间距表示的谱表高度。_staff height in tenths |
| [L1695](../tools/abc/xml2abc.py#L1695) | 根据毫米高度计算每个 tenth 对应的长度，再换成厘米。_tenths -&gt; mm |
| [L1696](../tools/abc/xml2abc.py#L1696) | 相邻谱线间距等于 10 个 tenths。_space between staff lines == 10 tenths |
| [L1697](../tools/abc/xml2abc.py#L1697) | abcm2ps 缩放比例为 1.0 时，谱线间距为 6 磅，即 0.2117 厘米。_0.2117 cm = 6pt = space between staff lines for scale = 1.0 in abcm2ps |
| [L1705](../tools/abc/xml2abc.py#L1705) | 跳过已处理的缩放比例 pagekeys&#91;0&#93;。_pagekeys &#91;0&#93; == scale already done, skip it |
| [L1708](../tools/abc/xml2abc.py#L1708) | 将页面尺寸和页边距换算为厘米。_-&gt; cm |
| [L1711](../tools/abc/xml2abc.py#L1711) | 跳过无法转换的非法数值。_just skip illegal values |
| [L1713](../tools/abc/xml2abc.py#L1713) | 统计音符分布，将声部归到音符数最多的谱表。_map voice to staff with majority voting |
| [L1714](../tools/abc/xml2abc.py#L1714) | 按声部和谱表两级统计出现次数。_{voice -&gt; {staff -&gt; n}} count occurrences of voice in staff |
| [L1715](../tools/abc/xml2abc.py#L1715) | 记录本分谱各声部对应的乐器 ID。_{voice -&gt; instrument id} for this part |
| [L1716](../tools/abc/xml2abc.py#L1716) | 保存声部编号。_voice id's |

## L1717–L1951

| 行号_Lines | 中文_English |
| --- | --- |
| [L1717](../tools/abc/xml2abc.py#L1717) | 记录至少有一个带符干音符的 XML 声部号，供指法谱使用。_XML voice nums with at least one note with a stem (for tab key) |
| [L1718](../tools/abc/xml2abc.py#L1718) | 分别保存谱表到声部列表和谱表到谱号的映射。_staff -&gt; &#91;voices&#93;, staff -&gt; clef |
| [L1720](../tools/abc/xml2abc.py#L1720) | 逐音统计谱表分配次数。_count staff allocations for all notes |
| [L1723](../tools/abc/xml2abc.py#L1723) | 用谱表号偏移修正 Sibelius 的声部编号冲突。_repair bug in Sibelius |
| [L1724](../tools/abc/xml2abc.py#L1724) | 收集本分谱使用的所有声部编号。_collect all used voice id's in this part |
| [L1730](../tools/abc/xml2abc.py#L1730) | 取声部 v 在各谱表上的计数。_counter for voice v |
| [L1731](../tools/abc/xml2abc.py#L1731) | 将声部 v 分配到谱表 sn 的次数加一。_++ number of allocations for staff sn |
| [L1737](../tools/abc/xml2abc.py#L1737) | XML 声部 v 至少含一个带符干的音符。_XML voice v has at least one stem |
| [L1741](../tools/abc/xml2abc.py#L1741) | 每个声部都选择分配次数最多的谱表。_choose staff with most allocations for each voice |
| [L1744](../tools/abc/xml2abc.py#L1744) | 声部 v 的音符数最多的谱表成为其归属谱表。_the winner: staff with most notes of voice v |
| [L1746](../tools/abc/xml2abc.py#L1746) | 建立声部到归属谱表的反向映射。_reverse map |
| [L1747](../tools/abc/xml2abc.py#L1747) | 记录 XML 声部 v 当前所在的谱表。_current staff of XML voice v |
| [L1749](../tools/abc/xml2abc.py#L1749) | vvmap 将 XML 声部号换成整首乐曲的 ABC 声部号。_vvmap: xml voice number -&gt; global abc voice number |
| [L1750](../tools/abc/xml2abc.py#L1750) | 默认用花括号连接同一分谱的多行谱表。_default: brace on staffs of one part |
| [L1751](../tools/abc/xml2abc.py#L1751) | s.stfMap 中的谱表号和声部号均沿用 XML 编号。_s.stfMap has xml staff and voice numbers |
| [L1753](../tools/abc/xml2abc.py#L1753) | 无符干状态的排列顺序与 locmap 一致。_same order as locmap |
| [L1754](../tools/abc/xml2abc.py#L1754) | 取谱表 stf 上的 ABC 声部号。_abc voice number of staff stf |
| [L1756](../tools/abc/xml2abc.py#L1756) | 通过 XML 谱表号查找谱号。_{xml staff number -&gt; clef} |
| [L1763](../tools/abc/xml2abc.py#L1763) | 对分谱中所有适用的指法谱声部启用自然音阶品位。_for all voices in the part |
| [L1764](../tools/abc/xml2abc.py#L1764) | 声部内所有音符均无符干时加上 nostems。_add nostems when all notes of voice had no stem |
| [L1767](../tools/abc/xml2abc.py#L1767) | 将 ABC 声部关联到 MIDI 设置。_map abc voices to midi settings |
| [L1768](../tools/abc/xml2abc.py#L1768) | 取当前分谱的 MIDI 设置。_get the midi settings for this part |
| [L1770](../tools/abc/xml2abc.py#L1770) | 缺省使用第一件乐器的设置。_default settings = first instrument |
| [L1772](../tools/abc/xml2abc.py#L1772) | 未定义乐器时使用通用默认值。_no instruments defined |
| [L1774](../tools/abc/xml2abc.py#L1774) | 依次取得 XML 和 ABC 声部号。_xml voice num, abc voice num |
| [L1776](../tools/abc/xml2abc.py#L1776) | 为当前声部建立打击乐音符映射。_map perc notes |
| [L1777](../tools/abc/xml2abc.py#L1777) | 同一分谱有多件乐器时，查找当前声部的乐器 ID。_get the instrument-id for part with multiple instruments |
| [L1778](../tools/abc/xml2abc.py#L1778) | 检查该 ID 是否对应 part-list 中定义的 midi-instrument。_id is defined as midi-instrument in part-list |
| [L1779](../tools/abc/xml2abc.py#L1779) | 按乐器 ID 取 MIDI 设置。_get midi settings for id |
| [L1781](../tools/abc/xml2abc.py#L1781) | 分谱只有一件乐器时沿用默认乐器的设置。_only one instrument for this part |
| [L1782](../tools/abc/xml2abc.py#L1782) | 按 ABC 声部号排序。_put abc voices in order |
| [L1786](../tools/abc/xml2abc.py#L1786) | 为全部指法谱声部添加 %%map 指令。_add %%map's for all tab voices |
| [L1796](../tools/abc/xml2abc.py#L1796) | 收集 SVG 定义所需的符头。_collect noteheads for SVG defs |
| [L1799](../tools/abc/xml2abc.py#L1799) | 汇总各分谱从 XML 到 ABC 的声部映射 vvmap。_collect xml-&gt;abc voice maps (vvmap) of all parts |
| [L1807](../tools/abc/xml2abc.py#L1807) | 本分谱的声部到谱表映射。_{voice -&gt; staff} for this part |
| [L1808](../tools/abc/xml2abc.py#L1808) | 将 XML 声部与 ABC 音符关联到 MIDI 音符及符头。_(xml voice, abc note) -&gt; (midi note, note head) |
| [L1809](../tools/abc/xml2abc.py#L1809) | 按 XML 谱表号记录当前谱号的八度变化。_xml staff number -&gt; current clef-octave-change |
| [L1810](../tools/abc/xml2abc.py#L1810) | 按 XML 谱表号记录当前 ABC 谱号。_xml staff number -&gt; current abc clef |
| [L1811](../tools/abc/xml2abc.py#L1811) | 按 XML 声部号记录当前符干方向。_xml voice number -&gt; current stem direction |
| [L1812](../tools/abc/xml2abc.py#L1812) | 用 XML 声部和 ABC 音符查找弦号及品位。_(xml voice, abc note) -&gt; (string, fret) |
| [L1813](../tools/abc/xml2abc.py#L1813) | 使用自然音阶品位。_use diatonic fretting |
| [L1815](../tools/abc/xml2abc.py#L1815) | 创建所有声部。_create all voices |
| [L1816](../tools/abc/xml2abc.py#L1816) | 跟踪已经反复的次数。_keep track of number of repititions |
| [L1817](../tools/abc/xml2abc.py#L1817) | 保存反复时要跳回的目标小节。_target measure of the repitition |
| [L1818](../tools/abc/xml2abc.py#L1818) | 逐小节记录当时生效的 divisions 值。_current value of &lt;divisions&gt; for each measure |
| [L1819](../tools/abc/xml2abc.py#L1819) | 保存小节的各项数据。_various measure data |
| [L1824](../tools/abc/xml2abc.py#L1824) | 每小节开始时清空临时升降记号状态。_passing accidentals are reset each measure |
| [L1834](../tools/abc/xml2abc.py#L1834) | 处理直接位于小节内的 sound 元素。_sound element directly in measure! |
| [L1855](../tools/abc/xml2abc.py#L1855) | 首次到达反复终点时跳回起始小节。_jump |
| [L1859](../tools/abc/xml2abc.py#L1859) | 反复完成后清零计数。_reset |
| [L1860](../tools/abc/xml2abc.py#L1860) | 继续向后处理，不再跳回。_just continue |
| [L1862](../tools/abc/xml2abc.py#L1862) | 移至下一小节。_on to the next measure |
| [L1863](../tools/abc/xml2abc.py#L1863) | 为缺少 stop 的小节反复补写结束信息。_close hanging measure-repeats without stop |
| [L1866](../tools/abc/xml2abc.py#L1866) | 更新全曲的谱表映射。_update global staff map |
| [L1869](../tools/abc/xml2abc.py#L1869) | 所有分谱均无音符时跳过输出。_skip output if no part has any notes |
| [L1877](../tools/abc/xml2abc.py#L1877) | 主程序入口。_Main Program |
| [L1920](../tools/abc/xml2abc.py#L1920) | 将选项解析为空列表或字符串列表。_==&gt; &#91;&#93; &#124; &#91;string&#93; |
| [L1946](../tools/abc/xml2abc.py#L1946) | 从压缩乐谱 .mxl 中提取 .xml 文件。_extract .xml file from .mxl file |
| [L1948](../tools/abc/xml2abc.py#L1948) | 假定每个 .mxl 归档都含有 XML 文件。_assume there is always an xml file in a mxl archive !! |
| [L1951](../tools/abc/xml2abc.py#L1951) | 假定每个归档只含一份 MusicXML 乐谱。_assume only one MusicXML file per archive |

## L1953–L1960

| 行号_Lines | 中文_English |
| --- | --- |
| [L1953](../tools/abc/xml2abc.py#L1953) | 打开未压缩的普通 XML 文件。_open regular xml file |
| [L1955](../tools/abc/xml2abc.py#L1955) | 创建全局 ABC 输出对象。_create global ABC output object |
| [L1956](../tools/abc/xml2abc.py#L1956) | 创建 XML 解析器。_xml parser |
| [L1958](../tools/abc/xml2abc.py#L1958) | 解析输入文件对象 fobj，将 ABC 乐谱写入 &lt;fnm&gt;.abc。_parse file fobj and write abc to &lt;fnm&gt;.abc |
| [L1960](../tools/abc/xml2abc.py#L1960) | 同时兼容 Python 2 和 Python 3。_works in python 2 &amp; 3 |
