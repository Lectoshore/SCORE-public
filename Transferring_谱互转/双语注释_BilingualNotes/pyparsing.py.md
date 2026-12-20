# 语法解析_Parsing · pyparsing.py

[目录_Index](README.md) · [原件_Source](../tools/abc/pyparsing.py)

SHA-256 `18ed9b200ae4e53198c672c5a2f173120bbec146d199a8e00bf457179008f386`

## L1–L272

| 行号_Lines | 中文_English |
| --- | --- |
| [L1](../tools/abc/pyparsing.py#L1) | pyparsing.py 模块。_module pyparsing.py |
| [L3](../tools/abc/pyparsing.py#L3) | 版权所有 © 2003–2013 Paul T. McGuire。_Copyright (c) 2003-2013  Paul T. McGuire |
| [L5](../tools/abc/pyparsing.py#L5) | 特此免费授予任何取得以下副本的人相应许可。_Permission is hereby granted, free of charge, to any person obtaining |
| [L6](../tools/abc/pyparsing.py#L6) | 副本包括本软件和随附的文档文件。_a copy of this software and associated documentation files (the |
| [L7](../tools/abc/pyparsing.py#L7) | 下文统称“软件”。获许可者可不受限制地处理软件，_"Software"), to deal in the Software without restriction, including |
| [L8](../tools/abc/pyparsing.py#L8) | 包括但不限于使用、复制、修改、合并、发布、_without limitation the rights to use, copy, modify, merge, publish, |
| [L9](../tools/abc/pyparsing.py#L9) | 分发、再许可或销售软件副本，_distribute, sublicense, and/or sell copies of the Software, and to |
| [L10](../tools/abc/pyparsing.py#L10) | 并可允许获提供本软件的其他人行使上述权利，_permit persons to whom the Software is furnished to do so, subject to |
| [L11](../tools/abc/pyparsing.py#L11) | 前提是遵守以下条件。_the following conditions: |
| [L13](../tools/abc/pyparsing.py#L13) | 上述版权声明和本许可声明_The above copyright notice and this permission notice shall be |
| [L14](../tools/abc/pyparsing.py#L14) | 必须保留在软件的所有副本或实质性部分中。_included in all copies or substantial portions of the Software. |
| [L16](../tools/abc/pyparsing.py#L16) | 软件按原样提供，不附带任何形式的担保，_THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, |
| [L17](../tools/abc/pyparsing.py#L17) | 无论明示或默示，包括但不限于_EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF |
| [L18](../tools/abc/pyparsing.py#L18) | 适销性、特定用途适用性和不侵权的担保。_MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. |
| [L19](../tools/abc/pyparsing.py#L19) | 无论何种情形，作者或版权持有人均不承担_IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY |
| [L20](../tools/abc/pyparsing.py#L20) | 任何索赔、损害赔偿或其他责任，无论诉因是合同、_CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, |
| [L21](../tools/abc/pyparsing.py#L21) | 侵权或其他事由，只要相关责任源自或涉及_TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE |
| [L22](../tools/abc/pyparsing.py#L22) | 本软件、软件的使用或其他处置行为。_SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE. |
| [L72](../tools/abc/pyparsing.py#L72) | 停用的调试语句向标准错误输出 pyparsing 版本号和版本时间。_&#126; sys.stderr.write( "testing pyparsing module, version %s, %s&#92;n" % (__version__,__versionTime__ ) ) |
| [L101](../tools/abc/pyparsing.py#L101) | 列出能作为解析动作的单参数内置函数。_build list of single arg builtins, that can be used as parse actions |
| [L109-L112](../tools/abc/pyparsing.py#L109-L112) | _ustr 可代替 str，先尝试 str(obj)，若发生 UnicodeEncodeError，再尝试 unicode(obj) 并按需编码。_Drop-in replacement for str(obj) that tries to be Unicode friendly. It first tries<br>str(obj). If that fails with a UnicodeEncodeError, then it tries unicode(obj). It<br>then &lt; returns the unicode object &#124; encodes it with the default encoding &#124; ... &gt;. |
| [L117](../tools/abc/pyparsing.py#L117) | 若直接转换成功，_ustr(obj) 和 str(obj) 的行为相同，_If this works, then _ustr(obj) has the same behaviour as str(obj), so |
| [L118](../tools/abc/pyparsing.py#L118) | 因此已有代码仍能正常工作。_it won't break any existing code. |
| [L122](../tools/abc/pyparsing.py#L122) | 此处引用 Python 文档中关于自定义字符串转换的规定。_The Python docs (http://docs.python.org/ref/customization.html#l2h-182) |
| [L123](../tools/abc/pyparsing.py#L123) | 文档要求返回字符串对象。这里的问题是，_state that "The return value must be a string object". However, does a |
| [L124](../tools/abc/pyparsing.py#L124) | unicode 对象作为 basestring 的子类，_unicode object (being a subclass of basestring) count as a "string |
| [L125](../tools/abc/pyparsing.py#L125) | 是否也符合“字符串对象”的定义？_object"? |
| [L126](../tools/abc/pyparsing.py#L126) | 若符合，就直接返回 unicode 对象。_If so, then return a unicode object: |
| [L128](../tools/abc/pyparsing.py#L128) | 否则需要编码，具体的错误处理方式有多种选择。_Else encode it... but how? There are many choices... :) |
| [L129](../tools/abc/pyparsing.py#L129) | 是否用转义序列替换无法编码的字符？_Replace unprintables with escape codes? |
| [L130](../tools/abc/pyparsing.py#L130) | 备选代码使用默认编码，并尝试用反斜杠转义表示无法编码的字符。_return unicode(obj).encode(sys.getdefaultencoding(), 'backslashreplace_errors') |
| [L131](../tools/abc/pyparsing.py#L131) | 是否用问号替换无法编码的字符？_Replace unprintables with question marks? |
| [L132](../tools/abc/pyparsing.py#L132) | 备选代码以默认编码转换，并采用 replace 替换策略。_return unicode(obj).encode(sys.getdefaultencoding(), 'replace') |
| [L133](../tools/abc/pyparsing.py#L133) | 其余编码策略在此省略。_... |
| [L135](../tools/abc/pyparsing.py#L135) | 按当前 Python 版本收集可用作解析动作的单参数内置函数。_build list of single arg builtins, tolerant of Python version, that can be used as parse actions |
| [L146](../tools/abc/pyparsing.py#L146) | 转义文本中的与号、尖括号、单双引号等特殊字符。_Escape &amp;, &lt;, &gt;, ", ', etc. in a string of data. |
| [L148](../tools/abc/pyparsing.py#L148) | 先替换与号，避免再次转义后来生成的实体。_ampersand must be replaced first |
| [L166](../tools/abc/pyparsing.py#L166) | 所有解析期异常的基类。_base exception class for all parsing runtime exceptions |
| [L167](../tools/abc/pyparsing.py#L167) | 解析时会大量创建这类对象，_Performance tuning: we construct a &#42;lot&#42; of these, so keep this |
| [L168](../tools/abc/pyparsing.py#L168) | 因此构造函数应尽量简短高效。_constructor as small and fast as possible |
| [L180-L184](../tools/abc/pyparsing.py#L180-L184) | 异常对象的 lineno、col、line 分别给出出错行号、列号和该行原文。_supported attributes by name are:<br>- lineno - returns the line number of the exception text<br>- col - returns the column number of the exception text<br>- line - returns the line containing the exception text |
| [L200-L202](../tools/abc/pyparsing.py#L200-L202) | 提取出错行并用特殊符号标出异常位置。_Extracts the exception line from the input string, and marks<br>the location of the exception with a special symbol. |
| [L214-L219](../tools/abc/pyparsing.py#L214-L219) | 表达式匹配失败时抛出此异常，可从 lineno、col、line 读取行号、列号和出错行。_exception thrown when parse expressions don't match class;<br>supported attributes by name are:<br>- lineno - returns the line number of the exception text<br>- col - returns the column number of the exception text<br>- line - returns the line containing the exception text |
| [L223-L224](../tools/abc/pyparsing.py#L223-L224) | 用户发现解析内容不一致时可抛出此异常，立即终止全部解析。_user-throwable exception thrown when inconsistent parse content<br>is found; stops all parsing immediately |
| [L228-L230](../tools/abc/pyparsing.py#L228-L230) | 遇到不可回溯的语法错误时，减号操作符对应的 ErrorStop 会在内部抛出类似 ParseFatalException 的异常并立即停止解析。_just like C{L{ParseFatalException}}, but thrown internally when an<br>C{L{ErrorStop&lt;And._ErrorStop&gt;}} ('-' operator) indicates that parsing is to stop immediately because<br>an unbacktrackable syntax error has been found |
| [L235](../tools/abc/pyparsing.py#L235) | 停用的 ReparseException 类继承自 ParseBaseException。_&#126; class ReparseException(ParseBaseException): |
| [L236](../tools/abc/pyparsing.py#L236) | 实验性设计允许解析动作抛出此异常，_&#126; """Experimental class - parse actions can raise this exception to cause |
| [L237](../tools/abc/pyparsing.py#L237) | 让 pyparsing 重新解析输入字符串。_&#126; pyparsing to reparse the input string: |
| [L238](../tools/abc/pyparsing.py#L238) | 可以替换输入文本，_&#126; - with a modified input string, and/or |
| [L239](../tools/abc/pyparsing.py#L239) | 也可以调整起始位置，两个选项可以同时使用。_&#126; - with a modified start location |
| [L240](../tools/abc/pyparsing.py#L240) | 先用构造函数设置 ReparseException 的参数，_&#126; Set the values of the ReparseException in the constructor, and raise the |
| [L241](../tools/abc/pyparsing.py#L241) | 再在解析动作中抛出异常，以启用新的文本或起点。_&#126; exception in a parse action to cause pyparsing to use the new string/location. |
| [L242](../tools/abc/pyparsing.py#L242) | 某个参数为 None 时，对应的值维持不变。_&#126; Setting the values as None causes no change to be made. |
| [L243](../tools/abc/pyparsing.py#L243) | 实验性重解析异常的说明至此结束。_&#126; """ |
| [L244](../tools/abc/pyparsing.py#L244) | 构造函数草案接收新文本 newstring 和重启位置 restartLoc。_&#126; def __init_( self, newstring, restartLoc ): |
| [L245](../tools/abc/pyparsing.py#L245) | 将替换后的输入保存到 newParseText。_&#126; self.newParseText = newstring |
| [L246](../tools/abc/pyparsing.py#L246) | 将重新开始解析的位置保存到 reparseLoc。_&#126; self.reparseLoc = restartLoc |
| [L249](../tools/abc/pyparsing.py#L249) | validate() 发现语法可能存在不当递归时抛出此异常。_exception thrown by C{validate()} if the grammar could be improperly recursive |
| [L267-L271](../tools/abc/pyparsing.py#L267-L271) | ParseResults 以结构化方式保存结果，可取长度、按列表下标读取，也可按结果名访问属性。_Structured parse results, to provide multiple means of access to the parsed data:<br>- as a list (C{len(results)})<br>- by list index (C{results&#91;0&#93;, results&#91;1&#93;}, etc.)<br>- by attribute (C{results.&lt;resultsName&gt;}) |
| [L272](../tools/abc/pyparsing.py#L272) | 停用的 __slots__ 声明列出词元列表、名称映射、初始化标志、父对象和弱引用等字段。_&#126; __slots__ = ( "__toklist", "__tokdict", "__doinit", "__name", "__parent", "__accumNames", "__weakref__" ) |

## L280–L761

| 行号_Lines | 中文_English |
| --- | --- |
| [L280](../tools/abc/pyparsing.py#L280) | 解析时会大量创建结果对象，_Performance tuning: we construct a &#42;lot&#42; of these, so keep this |
| [L281](../tools/abc/pyparsing.py#L281) | 因此要让构造函数尽量轻量。_constructor as small and fast as possible |
| [L298](../tools/abc/pyparsing.py#L298) | 此处始终返回 str，统一使用 _ustr 保持转换方式一致。_will always return a str, but use _ustr for consistency |
| [L342](../tools/abc/pyparsing.py#L342) | 把整数下标转换成切片。_convert int to slice |
| [L347](../tools/abc/pyparsing.py#L347) | 找出将要移除的下标。_get removed indices |
| [L350](../tools/abc/pyparsing.py#L350) | 删除词元后更新名称映射中的下标。_fixup indices in token dictionary |
| [L368](../tools/abc/pyparsing.py#L368) | 返回全部具名结果的键。_Returns all named result keys. |
| [L372-L373](../tools/abc/pyparsing.py#L372-L373) | 移除并返回指定元素，可用数字下标或字典键定位，默认取最后一项。_Removes and returns item at specified index (default=last).<br>Will work with either numeric indices or dict-key indicies. |
| [L379-L381](../tools/abc/pyparsing.py#L379-L381) | 按名称取结果，找不到时返回 defaultValue，未指定默认值则返回 None。_Returns named result matching the given key, or if there is no<br>such name, then returns the given C{defaultValue} or C{None} if no<br>C{defaultValue} is specified. |
| [L388](../tools/abc/pyparsing.py#L388) | 在解析所得的词元列表中按下标插入元素。_Inserts new element at location index in the list of parsed tokens. |
| [L390](../tools/abc/pyparsing.py#L390) | 插入词元后同步调整名称映射中的下标。_fixup indices in token dictionary |
| [L397](../tools/abc/pyparsing.py#L397) | 将具名结果的键值对作为元组列表返回。_Returns all named result keys and values as a list of tuples. |
| [L401](../tools/abc/pyparsing.py#L401) | 返回全部具名结果的值。_Returns all named result values. |
| [L405](../tools/abc/pyparsing.py#L405) | 检查名称是否未在 __slots__ 中声明。_name not in self.__slots__: |
| [L464](../tools/abc/pyparsing.py#L464) | 将匹配词元转换为字符串，按原嵌套层次以列表返回。_Returns the parse results as a nested list of matching tokens, all converted to strings. |
| [L474](../tools/abc/pyparsing.py#L474) | 将具名解析结果作为字典返回。_Returns the named parse results as dictionary. |
| [L478](../tools/abc/pyparsing.py#L478) | 创建并返回 ParseResults 的副本。_Returns a new copy of a C{ParseResults} object. |
| [L487](../tools/abc/pyparsing.py#L487) | 将解析结果转为 XML，为具名词元和列表生成相应标签。_Returns the parse results as XML. Tags are created for tokens and lists that have defined results names. |
| [L494](../tools/abc/pyparsing.py#L494) | 无需格式化时移除缩进。_collapse out indents if formatting is not desired |
| [L529](../tools/abc/pyparsing.py#L529) | 检查当前单个词元是否有结果名。_individual token, see if there is a name for it |
| [L554](../tools/abc/pyparsing.py#L554) | 返回此词元表达式的结果名。_Returns the results name for this token expression. |
| [L571-L573](../tools/abc/pyparsing.py#L571-L573) | 列出 ParseResults 内容以便调试。可用 indent 设置缩进，方便嵌入其他数据的分层输出。_Diagnostic method for listing out the contents of a C{ParseResults}.<br>Accepts an optional C{indent} argument so that this string can be embedded<br>in a nested display of other data. |
| [L591](../tools/abc/pyparsing.py#L591) | 支持 pickle 序列化与反序列化。_add support for pickle protocol |
| [L622-L630](../tools/abc/pyparsing.py#L622-L630) | 按换行符划分文本，返回从 1 开始的列号。parseString 默认展开制表符，计算偏移量时应使用相同的文本。_Returns current column within a string, counting newlines as line separators.<br>The first column is number 1.<br><br>Note: the default parsing behavior is to expand tabs in the input string<br>before starting the parsing process.  See L{I{ParserElement.parseString}&lt;ParserElement.parseString&gt;} for more information<br>on parsing strings containing C{&lt;TAB&gt;}s, and suggested methods to maintain a<br>consistent view of the parsed string, the parse location, and line and column<br>positions within the parsed string. |
| [L634-L642](../tools/abc/pyparsing.py#L634-L642) | 按换行符划分文本，返回从 1 开始的行号。parseString 默认展开制表符，核对位置时应保持文本一致。_Returns current line number within a string, counting newlines as line separators.<br>The first line is number 1.<br><br>Note: the default parsing behavior is to expand tabs in the input string<br>before starting the parsing process.  See L{I{ParserElement.parseString}&lt;ParserElement.parseString&gt;} for more information<br>on parsing strings containing C{&lt;TAB&gt;}s, and suggested methods to maintain a<br>consistent view of the parsed string, the parse location, and line and column<br>positions within the parsed string. |
| [L646-L647](../tools/abc/pyparsing.py#L646-L647) | 返回字符串中 loc 所在的整行文本，以换行符为界。_Returns the line of text containing loc within a string, counting newlines as line separators. |
| [L665](../tools/abc/pyparsing.py#L665) | 空调试动作，用于关闭解析过程中的调试输出。_'Do-nothing' debug action, to suppress debugging output during parsing. |
| [L668](../tools/abc/pyparsing.py#L668) | 此实现依赖 Python 3 的 nonlocal，Python 2 无法解析这种语法。_Only works on Python 3.x - nonlocal is toxic to Python 2 installs |
| [L669](../tools/abc/pyparsing.py#L669) | 装饰器草案按目标函数可接收的参数数量裁减实参。_&#126; 'decorator to trim function calls to match the arity of the target' |
| [L670](../tools/abc/pyparsing.py#L670) | _trim_arity 的草案接收目标函数和参数上限，默认上限为 3。_&#126; def _trim_arity(func, maxargs=3): |
| [L671](../tools/abc/pyparsing.py#L671) | 先检查目标函数是否为只接收一个参数的内置函数。_&#126; if func in singleArgBuiltins: |
| [L672](../tools/abc/pyparsing.py#L672) | 对这样的函数只传匹配到的词元 t，忽略输入文本和位置。_&#126; return lambda s,l,t: func(t) |
| [L673](../tools/abc/pyparsing.py#L673) | 初始时不跳过任何实参。_&#126; limit = 0 |
| [L674](../tools/abc/pyparsing.py#L674) | 初始时尚未确定函数的参数个数。_&#126; foundArity = False |
| [L675](../tools/abc/pyparsing.py#L675) | 包装函数接收数量不定的实参。_&#126; def wrapper(&#42;args): |
| [L676](../tools/abc/pyparsing.py#L676) | 通过 nonlocal 共享外层的裁减量和参数探测状态。_&#126; nonlocal limit,foundArity |
| [L677](../tools/abc/pyparsing.py#L677) | 循环尝试不同的传参方式。_&#126; while 1: |
| [L678](../tools/abc/pyparsing.py#L678) | 捕获试调用时出现的类型错误。_&#126; try: |
| [L679](../tools/abc/pyparsing.py#L679) | 跳过开头的 limit 个实参，再调用目标函数。_&#126; ret = func(&#42;args&#91;limit:&#93;) |
| [L680](../tools/abc/pyparsing.py#L680) | 调用成功，记下参数个数已确定。_&#126; foundArity = True |
| [L681](../tools/abc/pyparsing.py#L681) | 把目标函数的返回值交还调用方。_&#126; return ret |
| [L682](../tools/abc/pyparsing.py#L682) | 捕获 TypeError，判断是否应调整参数个数。_&#126; except TypeError: |
| [L683](../tools/abc/pyparsing.py#L683) | 已达到裁减上限或已确定参数个数时，不再尝试。_&#126; if limit == maxargs or foundArity: |
| [L684](../tools/abc/pyparsing.py#L684) | 原样抛出异常，保留函数内部错误。_&#126; raise |
| [L685](../tools/abc/pyparsing.py#L685) | 下轮再少传一个开头的实参。_&#126; limit += 1 |
| [L686](../tools/abc/pyparsing.py#L686) | 按新的参数个数重试。_&#126; continue |
| [L687](../tools/abc/pyparsing.py#L687) | 将包装函数作为装饰结果返回。_&#126; return wrapper |
| [L689](../tools/abc/pyparsing.py#L689) | 当前版本同时兼容 Python 2 和 Python 3。_this version is Python 2.x-3.x cross-compatible |
| [L690](../tools/abc/pyparsing.py#L690) | 装饰器按目标函数接收的参数个数裁减实参。_decorator to trim function calls to match the arity of the target |
| [L710](../tools/abc/pyparsing.py#L710) | 解析元素的抽象基类。_Abstract base level parser element class. |
| [L715-L716](../tools/abc/pyparsing.py#L715-L716) | 覆盖默认的空白字符集。_Overrides the default whitespace chars |
| [L721-L723](../tools/abc/pyparsing.py#L721-L723) | 指定将字符串字面量加入解析器时使用的元素类。_Set class to be used for inclusion of string literals into a parser. |
| [L730](../tools/abc/pyparsing.py#L730) | 不预设 self.name，让子类在需要时通过异常处理回调父类。_&#126; self.name = "&lt;unknown&gt;"  # don't define self.name, let subclasses try/except upcall |
| [L737](../tools/abc/pyparsing.py#L737) | 用于检测左递归。_used when checking for left-recursion |
| [L742](../tools/abc/pyparsing.py#L742) | 针对不推进解析位置的子类优化异常处理。_used to optimize exception handling for subclasses that don't advance parse index |
| [L744](../tools/abc/pyparsing.py#L744) | 决定具名结果只保留最后一次匹配，还是累积全部匹配。_used to mark results names as modal (report only last) or cumulative (list all) |
| [L745](../tools/abc/pyparsing.py#L745) | 用户自定义的调试动作。_custom debug actions |
| [L747](../tools/abc/pyparsing.py#L747) | 避免重复调用 preParse。_used to avoid redundant calls to preParse |
| [L751-L752](../tools/abc/pyparsing.py#L751-L752) | 复制 ParserElement，以便为同一匹配模式的不同副本指定各自的解析动作。_Make a copy of this C{ParserElement}.  Useful for defining different parse actions<br>for the same parsing pattern, using copies of the original parse element. |
| [L761](../tools/abc/pyparsing.py#L761) | 给表达式命名，便于调试时辨认。_Define name for this expression, for use in debugging. |

## L769–L1575

| 行号_Lines | 中文_English |
| --- | --- |
| [L769-L778](../tools/abc/pyparsing.py#L769-L778) | 为匹配词元设置可按属性访问的名称。返回表达式副本，便于同一模式复用不同名称，也可写成 expr("name")。_Define name for referencing matching tokens as a nested attribute<br>of the returned parse results.<br>NOTE: this returns a &#42;copy&#42; of the original C{ParserElement} object;<br>this is so that the client can define a basic element, such as an<br>integer, and reference it in multiple places with different names.<br><br>You can also set results names using the abbreviated syntax,<br>C{expr("name")} in place of C{expr.setResultsName("name")} -<br>see L{I{__call__}&lt;__call__&gt;}. |
| [L788-L791](../tools/abc/pyparsing.py#L788-L791) | 在解析此元素前进入 pdb。breakFlag 为 True 时开启，为 False 时关闭。_Method to invoke the Python pdb debugger when this element is<br>about to be parsed. Set C{breakFlag} to True to enable, False to<br>disable. |
| [L806-L821](../tools/abc/pyparsing.py#L806-L821) | 定义匹配成功后的动作。回调可接收输入文本、匹配位置和 ParseResults 三项参数，也可依次省略左侧参数。若返回修改过的词元，它们将替换原结果。_Define action to perform when successfully matching parse element definition.<br>Parse action fn is a callable method with 0-3 arguments, called as C{fn(s,loc,toks)},<br>C{fn(loc,toks)}, C{fn(toks)}, or just C{fn()}, where:<br>- s   = the original string being parsed (see note below)<br>- loc = the location of the matching substring<br>- toks = a list of the matched tokens, packaged as a C{L{ParseResults}} object<br>If the functions in fns modify the tokens, they can return them as the return<br>value from fn, and the modified list of tokens will replace the original.<br>Otherwise, fn does not need to return any value.<br><br>Note: the default parsing behavior is to expand tabs in the input string<br>before starting the parsing process.  See L{I{parseString}&lt;parseString&gt;} for more information<br>on parsing strings containing C{&lt;TAB&gt;}s, and suggested methods to maintain a<br>consistent view of the parsed string, the parse location, and line and column<br>positions within the parsed string. |
| [L827](../tools/abc/pyparsing.py#L827) | 将新的回调追加到表达式已有的解析动作列表。_Add parse action to expression's list of parse actions. See L{I{setParseAction}&lt;setParseAction&gt;}. |
| [L833-L841](../tools/abc/pyparsing.py#L833-L841) | 匹配失败时向回调传入文本、位置、失败表达式和异常。回调无需返回值，可抛出 ParseFatalException 立即终止解析。_Define action to perform if parsing fails at this expression.<br>Fail acton fn is a callable function that takes the arguments<br>C{fn(s,loc,expr,err)} where:<br>- s = string being parsed<br>- loc = location where expression match was attempted and failed<br>- expr = the parse expression that failed<br>- err = the exception thrown<br>The function returns no value.  It may throw C{L{ParseFatalException}}<br>if it is desired to stop parsing immediately. |
| [L876](../tools/abc/pyparsing.py#L876) | 已停用的性能分析装饰器。_&#126; @profile |
| [L878](../tools/abc/pyparsing.py#L878) | 原判断还检查了是否要求执行解析动作。_and doActions ) |
| [L881](../tools/abc/pyparsing.py#L881) | 调试时输出尝试匹配的表达式、文本位置以及行列号。_&#126; print ("Match",self,"at loc",loc,"(%d,%d)" % ( lineno(loc,instring), col(loc,instring) )) |
| [L895](../tools/abc/pyparsing.py#L895) | 调试时打印解析异常。_&#126; print ("Exception raised:", err) |
| [L929](../tools/abc/pyparsing.py#L929) | 调试时打印用户解析动作抛出的异常。_&#126; print "Exception raised in user parse action:", err |
| [L943](../tools/abc/pyparsing.py#L943) | 调试时打印匹配成功的表达式和返回词元列表。_&#126; print ("Matched",self,"-&gt;",retTokens.asList()) |
| [L955](../tools/abc/pyparsing.py#L955) | 回溯时常用相同的参数反复调用此方法。_this method gets repeatedly called during backtracking with the same arguments - |
| [L956](../tools/abc/pyparsing.py#L956) | 可按参数缓存结果，避免重新解析内部表达式。_we can cache these arguments and save ourselves the trouble of re-parsing the contained expression |
| [L976](../tools/abc/pyparsing.py#L976) | 缓存递归表达式的解析结果，减少回溯中的重复调用。_argument cache for optimizing repeated calls when backtracking through recursive expressions |
| [L984-L998](../tools/abc/pyparsing.py#L984-L998) | 启用 packrat 记忆化解析，同一位置的成功结果和异常都会缓存。缓存可能改变有副作用的解析动作的执行次数，因此默认关闭，需显式调用 ParserElement.enablePackrat()。_Enables "packrat" parsing, which adds memoizing to the parsing logic.<br>Repeated parse attempts at the same string location (which happens<br>often in many complex grammars) can immediately return a cached value,<br>instead of re-executing parsing/validating code.  Memoizing is done of<br>both valid results and parsing exceptions.<br><br>This speedup may break existing programs that use parse actions that<br>have side-effects.  For this reason, packrat parsing is disabled when<br>you first import pyparsing.  To activate the packrat feature, your<br>program must call the class method C{ParserElement.enablePackrat()}.  If<br>your program uses C{psyco} to "compile as you go", you must call<br>C{enablePackrat} before calling C{psyco.full()}.  If you do not do this,<br>Python will crash.  For best results, call C{enablePackrat()} immediately<br>after importing pyparsing. |
| [L1005-L1025](../tools/abc/pyparsing.py#L1005-L1025) | parseString 是解析整段文本的主入口。parseAll=True 要求匹配至末尾。默认先展开制表符，按 loc 取原文时须保持偏移量一致。_Execute the parse expression with the given string.<br>This is the main interface to the client code, once the complete<br>expression has been built.<br><br>If you want the grammar to require that the entire input string be<br>successfully parsed, then set C{parseAll} to True (equivalent to ending<br>the grammar with C{L{StringEnd()}}).<br><br>Note: C{parseString} implicitly calls C{expandtabs()} on the input string,<br>in order to report proper column numbers in parse actions.<br>If the input string contains tabs and<br>the grammar uses parse actions that use the C{loc} argument to index into the<br>string being parsed, you can ensure you have a consistent view of the input<br>string by:<br>- calling C{parseWithTabs} on your grammar before calling C{parseString}<br>(see L{I{parseWithTabs}&lt;parseWithTabs&gt;})<br>- define your parse action using the full C{(s,loc,toks)} signature, and<br>reference the input string using the parse action's C{s} argument<br>- explictly expand the tabs in your input string before calling<br>C{parseString} |
| [L1029](../tools/abc/pyparsing.py#L1029) | 已停用的选项会将结果保存为列表。_&#126; self.saveAsList = True |
| [L1044](../tools/abc/pyparsing.py#L1044) | 在此捕获并重新抛出异常，去掉 pyparsing 的内部调用栈。_catch and re-raise exception from here, clears out pyparsing internal stack trace |
| [L1050-L1057](../tools/abc/pyparsing.py#L1050-L1057) | 扫描文本，逐次返回匹配词元及起止位置。maxMatches 限制次数，overlap 允许重叠匹配。偏移量相对于实际解析的文本。_Scan the input string for expression matches.  Each match will return the<br>matching tokens, start location, and end location.  May be called with optional<br>C{maxMatches} argument, to clip scanning after 'n' matches are found.  If<br>C{overlap} is specified, then overlapping matches will be reported.<br><br>Note that the start and end locations are reported relative to the string<br>being parsed.  See L{I{parseString}&lt;parseString&gt;} for more information on parsing<br>strings with embedded tabs. |
| [L1096](../tools/abc/pyparsing.py#L1096) | 在扫描入口重新抛出异常，隐藏库内部的调用栈。_catch and re-raise exception from here, clears out pyparsing internal stack trace |
| [L1100-L1105](../tools/abc/pyparsing.py#L1100-L1105) | transformString 使用 scanString 定位匹配片段，再用解析动作返回的词元替换原文并返回转换后的字符串。_Extension to C{L{scanString}}, to modify matching text with modified tokens that may<br>be returned from a parse action.  To use C{transformString}, define a grammar and<br>attach a parse action to it that modifies the returned token list.<br>Invoking C{transformString()} on a target string will then scan for matches,<br>and replace the matched text patterns according to the logic in the parse<br>action.  C{transformString()} returns the resulting transformed string. |
| [L1108](../tools/abc/pyparsing.py#L1108) | 保留原有制表符，尽量避免改变无关文本，_force preservation of &lt;TAB&gt;s, to minimize unwanted transformation of string, and to |
| [L1109](../tools/abc/pyparsing.py#L1109) | 也让 transformString 和 scanString 使用相同的位置坐标。_keep string locs straight between transformString and scanString |
| [L1129](../tools/abc/pyparsing.py#L1129) | 在转换入口重新抛出异常，省略库内部的调用栈。_catch and re-raise exception from here, clears out pyparsing internal stack trace |
| [L1133-L1136](../tools/abc/pyparsing.py#L1133-L1136) | 搜索并直接取得匹配词元，可用 maxMatches 限制返回的匹配次数。_Another extension to C{L{scanString}}, simplifying the access to the tokens found<br>to match the given parse expression.  May be called with optional<br>C{maxMatches} argument, to clip searching after 'n' matches are found. |
| [L1143](../tools/abc/pyparsing.py#L1143) | 在搜索入口重新抛出异常，去掉内部解析栈。_catch and re-raise exception from here, clears out pyparsing internal stack trace |
| [L1147](../tools/abc/pyparsing.py#L1147) | 加号把表达式连接成按顺序匹配的 And。_Implementation of + operator - returns C{L{And}} |
| [L1157](../tools/abc/pyparsing.py#L1157) | 处理加号左侧不是 ParserElement 的情况。_Implementation of + operator when left operand is not a C{L{ParserElement}} |
| [L1167](../tools/abc/pyparsing.py#L1167) | 减号构造带错误停止标记的 And，指定位置之后若失败便禁止回溯。_Implementation of - operator, returns C{L{And}} with error stop |
| [L1177](../tools/abc/pyparsing.py#L1177) | 处理减号左侧不是 ParserElement 的情况。_Implementation of - operator when left operand is not a C{L{ParserElement}} |
| [L1187-L1205](../tools/abc/pyparsing.py#L1187-L1205) | 乘号表示重复匹配。整数指定固定次数，二元组指定最少和最多次数，None 可省略一侧限制。例如 (1, None) 表示至少一次。_Implementation of &#42; operator, allows use of C{expr &#42; 3} in place of<br>C{expr + expr + expr}.  Expressions may also me multiplied by a 2-integer<br>tuple, similar to C{{min,max}} multipliers in regular expressions.  Tuples<br>may also include C{None} as in:<br>- C{expr&#42;(n,None)} or C{expr&#42;(n,)} is equivalent<br>to C{expr&#42;n + L{ZeroOrMore}(expr)}<br>(read as "at least n instances of C{expr}")<br>- C{expr&#42;(None,n)} is equivalent to C{expr&#42;(0,n)}<br>(read as "0 to n instances of C{expr}")<br>- C{expr&#42;(None,None)} is equivalent to C{L{ZeroOrMore}(expr)}<br>- C{expr&#42;(1,None)} is equivalent to C{L{OneOrMore}(expr)}<br><br>Note that C{expr&#42;(None,n)} does not raise an exception if<br>more than n exprs exist in the input stream; that is,<br>C{expr&#42;(None,n)} does not enforce a maximum number of expr<br>occurrences.  If this behavior is desired, then write<br>C{expr&#42;(None,n) + &#126;expr} |
| [L1258](../tools/abc/pyparsing.py#L1258) | 竖线构造 MatchFirst，按顺序采用第一个成功的匹配。_Implementation of &#124; operator - returns C{L{MatchFirst}} |
| [L1268](../tools/abc/pyparsing.py#L1268) | 处理竖线左侧不是 ParserElement 的情况。_Implementation of &#124; operator when left operand is not a C{L{ParserElement}} |
| [L1278](../tools/abc/pyparsing.py#L1278) | 脱字符构造 Or，优先选择最长匹配。_Implementation of ^ operator - returns C{L{Or}} |
| [L1288](../tools/abc/pyparsing.py#L1288) | 处理脱字符左侧不是 ParserElement 的情况。_Implementation of ^ operator when left operand is not a C{L{ParserElement}} |
| [L1298](../tools/abc/pyparsing.py#L1298) | 与号构造 Each，允许各个子表达式以任意顺序出现。_Implementation of &amp; operator - returns C{L{Each}} |
| [L1308](../tools/abc/pyparsing.py#L1308) | 处理与号左侧不是 ParserElement 的情况。_Implementation of &amp; operator when left operand is not a C{L{ParserElement}} |
| [L1318](../tools/abc/pyparsing.py#L1318) | 波浪号构造 NotAny，要求当前位置不能匹配指定表达式。_Implementation of &#126; operator - returns C{L{NotAny}} |
| [L1322-L1329](../tools/abc/pyparsing.py#L1322-L1329) | expr("name") 是 setResultsName 的简写。名称末尾带星号时累积该名称的所有匹配。_Shortcut for C{L{setResultsName}}, with C{listAllMatches=default}::<br>userdata = Word(alphas).setResultsName("name") + Word(nums+"-").setResultsName("socsecno")<br>could be written as::<br>userdata = Word(alphas)("name") + Word(nums+"-")("socsecno")<br><br>If C{name} is given with a trailing C{'&#42;'} character, then C{listAllMatches} will be<br>passed as C{True}. |
| [L1333-L1335](../tools/abc/pyparsing.py#L1333-L1335) | 让此元素参与匹配但不写入结果，常用于过滤标点。_Suppresses the output of this C{ParserElement}; useful to keep punctuation from<br>cluttering up returned output. |
| [L1339-L1342](../tools/abc/pyparsing.py#L1339-L1342) | 匹配前保留空白字符，适合对空白敏感的语法。_Disables the skipping of whitespace before matching the characters in the<br>C{ParserElement}'s defined pattern.  This is normally only used internally by<br>the pyparsing module, but may be needed in some whitespace-sensitive grammars. |
| [L1347-L1348](../tools/abc/pyparsing.py#L1347-L1348) | 为当前元素另设空白字符集。_Overrides the default whitespace chars |
| [L1355-L1357](../tools/abc/pyparsing.py#L1355-L1357) | 保留输入中的制表符。若语法需要直接匹配制表符，应在 parseString 之前调用。_Overrides default behavior to expand C{&lt;TAB&gt;}s to spaces before parsing the input string.<br>Must be called before C{parseString} when the input grammar contains elements that<br>match C{&lt;TAB&gt;} characters. |
| [L1362-L1365](../tools/abc/pyparsing.py#L1362-L1365) | 指定解析时忽略的表达式，例如注释。可多次调用以增加其他忽略规则。_Define expression to be ignored (e.g., comments) while doing pattern<br>matching; may be called repeatedly, to define multiple comment or other<br>ignorable patterns. |
| [L1374](../tools/abc/pyparsing.py#L1374) | 设置模式匹配时使用的调试输出动作。_Enable display of debugging messages while doing pattern matching. |
| [L1382-L1383](../tools/abc/pyparsing.py#L1382-L1383) | 用 flag 开启或关闭模式匹配时的调试输出。_Enable display of debugging messages while doing pattern matching.<br>Set C{flag} to True to enable, False to disable. |
| [L1405](../tools/abc/pyparsing.py#L1405) | 检查表达式的结构是否合法，排查可能导致无限递归的定义。_Check defined expressions for valid structure, check for infinite recursive definitions. |
| [L1409-L1412](../tools/abc/pyparsing.py#L1409-L1412) | 解析文件对象或文件路径。传入路径时先读取整个文件并关闭，再执行解析。_Execute the parse expression on the given file or filename.<br>If a filename is specified (instead of a file object),<br>the entire file is opened, read, and closed before parsing. |
| [L1425](../tools/abc/pyparsing.py#L1425) | 在文件解析入口重新抛出异常，省略内部解析栈。_catch and re-raise exception from here, clears out pyparsing internal stack trace |
| [L1454](../tools/abc/pyparsing.py#L1454) | 定义原子匹配模式的 ParserElement 抽象子类。_Abstract C{ParserElement} subclass, for defining atomic matching patterns. |
| [L1465](../tools/abc/pyparsing.py#L1465) | 空词元总能匹配成功。_An empty token, will always match. |
| [L1474](../tools/abc/pyparsing.py#L1474) | 永远不会匹配成功的词元。_A token that will never match. |
| [L1487](../tools/abc/pyparsing.py#L1487) | 严格匹配指定的字符串字面量。_Token to exactly match a specified string. |
| [L1503](../tools/abc/pyparsing.py#L1503) | 此函数调用频繁，需要减少每次匹配的开销。_Performance tuning: this routine gets called a &#42;lot&#42; |
| [L1504](../tools/abc/pyparsing.py#L1504) | 若目标字符串只有一个字符，且首字符已经匹配，_if this is a single character match string  and the first character matches, |
| [L1505](../tools/abc/pyparsing.py#L1505) | 就立即返回，省去 startswith 调用。_short-circuit as quickly as possible, and avoid calling startswith |
| [L1506](../tools/abc/pyparsing.py#L1506) | 已停用的性能分析装饰器。_&#126; @profile |
| [L1516-L1524](../tools/abc/pyparsing.py#L1516-L1524) | Keyword 要求匹配完整关键字，不能截取标识符前缀。identChars 定义标识符可用字符，caseless 控制是否忽略大小写。_Token to exactly match a specified string as a keyword, that is, it must be<br>immediately followed by a non-keyword character.  Compare with C{L{Literal}}::<br>Literal("if") will match the leading C{'if'} in C{'ifAndOnlyIf'}.<br>Keyword("if") will not; it will only match the leading C{'if'} in C{'if x=1'}, or C{'if(y==2)'}<br>Accepts two optional constructor arguments in addition to the keyword string:<br>C{identChars} is a string of characters that would be valid identifier characters,<br>defaulting to all alphanumerics + "_" and "$"; C{caseless} allows case-insensitive<br>matching, default is C{False}. |
| [L1566-L1567](../tools/abc/pyparsing.py#L1566-L1567) | 覆盖判定关键字边界所用的默认字符集。_Overrides the default Keyword chars |
| [L1572-L1575](../tools/abc/pyparsing.py#L1572-L1575) | 匹配时忽略大小写，结果使用定义字面量时的大小写形式。_Token to match a specified string, ignoring case of letters.<br>Note: the matched results will always be in the case of the given<br>match string, NOT the case of the input text. |

## L1578–L3008

| 行号_Lines | 中文_English |
| --- | --- |
| [L1578](../tools/abc/pyparsing.py#L1578) | 保存定义时的原始字符串。_Preserve the defining literal. |
| [L1599-L1609](../tools/abc/pyparsing.py#L1599-L1609) | 按首字符集和后续字符集匹配单词。min 至少为 1，max 或 exact 为 0 表示对应限制未启用，exclude 可排除特定字符。_Token for matching words composed of allowed character sets.<br>Defined with string containing all allowed initial characters,<br>an optional string containing allowed body characters (if omitted,<br>defaults to the initial character set), and an optional minimum,<br>maximum, and/or exact length.  The default value for C{min} is 1 (a<br>minimum value &lt; 1 is not valid); the default values for C{max} and C{exact}<br>are 0, meaning no maximum or exact length restriction. An optional<br>C{exclude} parameter can list characters that might be found in<br>the input C{bodyChars} string; useful to define a word of all printables<br>except for one or two characters, for instance. |
| [L1723-L1725](../tools/abc/pyparsing.py#L1723-L1725) | 用 Python re 模块支持的正则表达式匹配字符串。_Token for matching strings that match a given regular expression.<br>Defined with string specifying the regular expression in a form recognized by the inbuilt Python re module. |
| [L1728](../tools/abc/pyparsing.py#L1728) | 将 pattern 和 flags 原样传给 re.compile()，语法和标志遵循 re 的约定。_The parameters C{pattern} and C{flags} are passed to the C{re.compile()} function as-is. See the Python C{re} module for an explanation of the acceptable patterns and flags. |
| [L1787-L1788](../tools/abc/pyparsing.py#L1787-L1788) | 匹配由指定引号界定的字符串。_Token for matching strings that are delimited by quoting characters. |
| [L1790-L1798](../tools/abc/pyparsing.py#L1790-L1798) | quoteChar 和 endQuoteChar 指定起止引号，escChar 和 escQuote 规定转义方式，multiline 控制跨行，unquoteResults 控制结果是否去掉引号。_Defined with the following parameters:<br>- quoteChar - string of one or more characters defining the quote delimiting string<br>- escChar - character to escape quotes, typically backslash (default=None)<br>- escQuote - special quote sequence to escape an embedded quote string (such as SQL's "" to escape an embedded ") (default=None)<br>- multiline - boolean indicating whether quotes can span multiple lines (default=C{False})<br>- unquoteResults - boolean indicating whether the matched text should be unquoted (default=C{True})<br>- endQuoteChar - string of one or more characters defining the end of the quote delimited string (default=C{None} =&gt; same as quoteChar) |
| [L1801](../tools/abc/pyparsing.py#L1801) | 去掉引号定义两端的空白，以免影响匹配。_remove white space from quote chars - wont work anyway |
| [L1873](../tools/abc/pyparsing.py#L1873) | 移除匹配文本外层的引号。_strip off quotes |
| [L1877](../tools/abc/pyparsing.py#L1877) | 还原转义字符。_replace escaped characters |
| [L1881](../tools/abc/pyparsing.py#L1881) | 还原字符串内部转义过的引号。_replace escaped quotes |
| [L1900-L1905](../tools/abc/pyparsing.py#L1900-L1905) | 匹配不含指定禁用字符的单词。最短长度默认为 1，最长长度和精确长度设为 0 时不作对应限制。_Token for matching words composed of characters &#42;not&#42; in a given set.<br>Defined with string containing all disallowed characters, and an optional<br>minimum, maximum, and/or exact length.  The default value for C{min} is 1 (a<br>minimum value &lt; 1 is not valid); the default values for C{max} and C{exact}<br>are 0, meaning no maximum or exact length restriction. |
| [L1962-L1966](../tools/abc/pyparsing.py#L1962-L1966) | 显式匹配有语法意义的空白，默认包括空格、制表符、回车与换行。长度参数与 Word 一致。_Special matching class for matching whitespace.  Normally, whitespace is ignored<br>by pyparsing grammars.  This class is included when some whitespace structures<br>are significant.  Define with a string containing the whitespace characters to be<br>matched; default is C{" &#92;t&#92;r&#92;n"}.  Also takes optional C{min}, C{max}, and C{exact} arguments,<br>as defined for the C{L{Word}} class. |
| [L1978](../tools/abc/pyparsing.py#L1978) | 已停用的 leaveWhitespace 调用可保留前导空白。_&#126; self.leaveWhitespace() |
| [L2018](../tools/abc/pyparsing.py#L2018) | 将解析位置推进到指定列，适合提取定宽表格数据。_Token to advance to a specific column of input text; useful for tabular report scraping. |
| [L2041](../tools/abc/pyparsing.py#L2041) | 检查当前位置是否为行首。_Matches if current position is at the beginning of a line within the parse string |
| [L2056](../tools/abc/pyparsing.py#L2056) | 判断当前位置是否偏离第 1 列。_col(loc, instring) != 1: |
| [L2061](../tools/abc/pyparsing.py#L2061) | 检查当前位置是否为行尾。_Matches if current position is at the end of a line within the parse string |
| [L2079](../tools/abc/pyparsing.py#L2079) | 检查当前位置是否位于输入字符串的开头。_Matches if current position is at the beginning of the parse string |
| [L2086](../tools/abc/pyparsing.py#L2086) | 确认此前的文本是否全是空白或允许忽略的内容。_see if entire string up to here is just whitespace and ignoreables |
| [L2092](../tools/abc/pyparsing.py#L2092) | 检查是否到达输入字符串末尾。_Matches if current position is at the end of the parse string |
| [L2108-L2113](../tools/abc/pyparsing.py#L2108-L2113) | 匹配词首，前一个字符不得属于 wordChars。WordStart(alphanums) 可模拟正则词边界，也能在行首或字符串开头匹配。_Matches if the current position is at the beginning of a Word, and<br>is not preceded by any character in a given set of C{wordChars}<br>(default=C{printables}). To emulate the C{&#92;b} behavior of regular expressions,<br>use C{WordStart(alphanums)}. C{WordStart} will also match at the beginning of<br>the string being parsed, or at the beginning of a line. |
| [L2127-L2132](../tools/abc/pyparsing.py#L2127-L2132) | 匹配词尾，后一个字符不得属于 wordChars。WordEnd(alphanums) 可模拟正则词边界，也能在行尾或字符串末尾匹配。_Matches if the current position is at the end of a Word, and<br>is not followed by any character in a given set of C{wordChars}<br>(default=C{printables}). To emulate the C{&#92;b} behavior of regular expressions,<br>use C{WordEnd(alphanums)}. C{WordEnd} will also match at the end of<br>the string being parsed, or at the end of a line. |
| [L2149](../tools/abc/pyparsing.py#L2149) | 组合表达式并对匹配词元进行后处理的 ParserElement 抽象子类。_Abstract subclass of ParserElement, for combining and post-processing parsed tokens. |
| [L2172-L2173](../tools/abc/pyparsing.py#L2172-L2173) | 扩展基类 leaveWhitespace，让所有子表达式一同保留空白。_Extends C{leaveWhitespace} defined in base class, and also invokes C{leaveWhitespace} on<br>all contained expressions. |
| [L2208](../tools/abc/pyparsing.py#L2208) | 把多层嵌套的 And 展平成一个按原顺序排列的表达式。_collapse nested And's of the form And( And( And( a,b), c), d) to And( a,b,c,d ) |
| [L2209](../tools/abc/pyparsing.py#L2209) | 只展开未绑定解析动作和结果名的内层 And。_but only if there are no parse actions or resultsNames on the nested And's |
| [L2210](../tools/abc/pyparsing.py#L2210) | Or 和 MatchFirst 也采用同样的展开条件。_(likewise for Or's and MatchFirst's) |
| [L2250-L2253](../tools/abc/pyparsing.py#L2250-L2253) | And 要求各表达式依次匹配，允许中间有空白，可用加号构造。_Requires all given C{ParseExpression}s to be found in the given order.<br>Expressions may be separated by whitespace.<br>May be constructed using the C{'+'} operator. |
| [L2273](../tools/abc/pyparsing.py#L2273) | 调用首个元素的 _parse 时，最后一个参数传入 False，_pass False as last arg to _parse for first element, since we already |
| [L2274](../tools/abc/pyparsing.py#L2274) | 因为 And 在此前的预处理阶段已经处理了这段输入。_pre-parsed the string as part of our And pre-parsing |
| [L2300](../tools/abc/pyparsing.py#L2300) | 将当前元素和另一个元素按顺序组合成 And。_And( &#91; self, other &#93; ) |
| [L2320-L2323](../tools/abc/pyparsing.py#L2320-L2323) | Or 要求至少一个表达式成功，多项成功时选匹配文本最长的一项，可用脱字符构造。_Requires that at least one C{ParseExpression} is found.<br>If two expressions match, the expression that matches the longest string will be used.<br>May be constructed using the C{'^'} operator. |
| [L2364](../tools/abc/pyparsing.py#L2364) | 用 Or 组合两个候选表达式，按匹配长度选择。_Or( &#91; self, other &#93; ) |
| [L2382-L2385](../tools/abc/pyparsing.py#L2382-L2385) | MatchFirst 依次尝试候选表达式，采用首个成功结果，可用竖线构造。_Requires that at least one C{ParseExpression} is found.<br>If two expressions match, the first one listed is the one that will match.<br>May be constructed using the C{'&#124;'} operator. |
| [L2413](../tools/abc/pyparsing.py#L2413) | 如果没有候选成功，抛出匹配推进最远的一项所产生的异常。_only got here if no expression matched, raise exception for match that made it the furthest |
| [L2423](../tools/abc/pyparsing.py#L2423) | 用 MatchFirst 组合当前元素与下一个候选。_MatchFirst( &#91; self, other &#93; ) |
| [L2441-L2444](../tools/abc/pyparsing.py#L2441-L2444) | Each 要求所有指定表达式都出现，顺序不限，允许夹杂空白，可用与号构造。_Requires all given C{ParseExpression}s to be found, but in any order.<br>Expressions may be separated by whitespace.<br>May be constructed using the C{'&amp;'} operator. |
| [L2492](../tools/abc/pyparsing.py#L2492) | 补上未命中的 Optional 项，以便返回其默认值。_add any unmatched Optionals, in case they have default values defined |
| [L2529](../tools/abc/pyparsing.py#L2529) | 负责组合和后处理解析词元的 ParserElement 抽象子类。_Abstract subclass of C{ParserElement}, for combining and post-processing parsed tokens. |
| [L2601-L2604](../tools/abc/pyparsing.py#L2601-L2604) | FollowedBy 检查当前位置能否匹配目标表达式，不推进输入位置，返回空词元列表。_Lookahead matching of the given parse expression.  C{FollowedBy}<br>does &#42;not&#42; advance the parsing position within the input string, it only<br>verifies that the specified parse expression matches at the current<br>position.  C{FollowedBy} always returns a null token list. |
| [L2615-L2619](../tools/abc/pyparsing.py#L2615-L2619) | NotAny 要求当前位置不能匹配目标表达式，保留前导空白，不推进位置，返回空列表，可用波浪号构造。_Lookahead to disallow matching with the given parse expression.  C{NotAny}<br>does &#42;not&#42; advance the parsing position within the input string, it only<br>verifies that the specified parse expression does &#42;not&#42; match at the current<br>position.  Also, C{NotAny} does &#42;not&#42; skip over leading whitespace. C{NotAny}<br>always returns a null token list.  May be constructed using the '&#126;' operator. |
| [L2622](../tools/abc/pyparsing.py#L2622) | 此处停用了调用 leaveWhitespace 的方案。_&#126; self.leaveWhitespace() |
| [L2623](../tools/abc/pyparsing.py#L2623) | 直接控制本层空白处理，避免 leaveWhitespace 把设置传播给子表达式。_do NOT use self.leaveWhitespace(), don't want to propagate to exprs |
| [L2647](../tools/abc/pyparsing.py#L2647) | 允许表达式匹配零次或多次。_Optional repetition of zero or more of the given expression. |
| [L2686](../tools/abc/pyparsing.py#L2686) | 要求表达式匹配一次或多次。_Repetition of one or more of the given expression. |
| [L2688](../tools/abc/pyparsing.py#L2688) | 先保证至少有一次匹配。_must be at least one |
| [L2728-L2731](../tools/abc/pyparsing.py#L2728-L2731) | 表达式可选，未匹配时可返回指定的默认字符串。_Optional matching of the given expression.<br>A default return string can also be specified, if the optional expression<br>is not found. |
| [L2762-L2767](../tools/abc/pyparsing.py#L2762-L2767) | 跳过文本直到目标出现。include=True 时同时返回跳过的文本和目标，ignore 可排除引号、注释里的伪匹配。_Token for skipping over all undefined text until the matched expression is found.<br>If C{include} is set to true, the matched expression is also parsed (the skipped text<br>and matched expression are returned as a 2-element list).  The C{ignore}<br>argument is used to define grammars (typically quoted strings and comments) that<br>might contain false matches. |
| [L2801](../tools/abc/pyparsing.py#L2801) | 调试时记录遇到 ignoreExpr 后解析位置推进到哪里。_print("found ignoreExpr, advance to", loc) |
| [L2824-L2837](../tools/abc/pyparsing.py#L2824-L2837) | 用 Forward 预声明递归语法，再以双左移运算符赋值。竖线优先级较低，多个备选项须整体加括号，以免只赋入第一项。_Forward declaration of an expression to be defined later -<br>used for recursive grammars, such as algebraic infix notation.<br>When the expression is known, it is assigned to the C{Forward} variable using the '&lt;&lt;' operator.<br><br>Note: take care when assigning to C{Forward} not to overlook precedence of operators.<br>Specifically, '&#124;' has a lower precedence than '&lt;&lt;', so that::<br>fwdExpr &lt;&lt; a &#124; b &#124; c<br>will actually be evaluated as::<br>(fwdExpr &lt;&lt; a) &#124; b &#124; c<br>thereby leaving b and c out as parseable alternatives.  It is recommended that you<br>explicitly group the values inserted into the C{Forward}::<br>fwdExpr &lt;&lt; (a &#124; b &#124; c)<br>Converting to use the '&lt;&lt;=' operator instead will avoid this problem. |
| [L2907](../tools/abc/pyparsing.py#L2907) | 对已解析结果执行转换的抽象子类。_Abstract subclass of C{ParseExpression}, for converting parsed results. |
| [L2909](../tools/abc/pyparsing.py#L2909) | 此处原计划额外传入 savelist，控制是否保留列表形式。_, savelist ) |
| [L2913](../tools/abc/pyparsing.py#L2913) | 把所有匹配词元转为大写。_Converter to upper case all matching tokens. |
| [L2924-L2927](../tools/abc/pyparsing.py#L2924-L2927) | 将词元拼接为一个字符串。默认要求各段在原文中相邻，可用 adjacent=False 允许间隔。_Converter to concatenate all matching tokens to a single string.<br>By default, the matching patterns must also be contiguous in the input string;<br>this can be disabled by specifying C{'adjacent=False'} in the constructor. |
| [L2930](../tools/abc/pyparsing.py#L2930) | 内层表达式保留空白，只在外层 Combine 开头恢复跳过空白的行为。_suppress whitespace-stripping in contained parse expressions, but re-enable it on the Combine itself |
| [L2956](../tools/abc/pyparsing.py#L2956) | 把匹配词元分组为列表，适合保留 ZeroOrMore 或 OneOrMore 的分组结构。_Converter to return the matched tokens as a list - useful for returning tokens of C{L{ZeroOrMore}} and C{L{OneOrMore}} expressions. |
| [L2965-L2968](../tools/abc/pyparsing.py#L2965-L2968) | 让重复匹配结果既可当作列表，也能以每组首个词元为键访问，适合用首列索引表格数据。_Converter to return a repetitive expression as a list, but also as a dictionary.<br>Each element can also be referenced using the first token in the expression as its key.<br>Useful for tabular report scraping when the first column can be used as a item key. |
| [L2985](../tools/abc/pyparsing.py#L2985) | 备选实现将 i 封装为 ParseResults。_ParseResults(i) |
| [L2999](../tools/abc/pyparsing.py#L2999) | 匹配表达式后丢弃它的返回词元。_Converter for ignoring the results of a parsed expression. |
| [L3008](../tools/abc/pyparsing.py#L3008) | 包装解析动作，保证它只执行一次。_Wrapper for parse actions, to ensure they are only called once. |

## L3022–L3656

| 行号_Lines | 中文_English |
| --- | --- |
| [L3022](../tools/abc/pyparsing.py#L3022) | 用装饰器跟踪解析动作，便于调试。_Decorator for debugging parse actions. |
| [L3044](../tools/abc/pyparsing.py#L3044) | 下列函数是模块级辅助工具。_global helpers |
| [L3047-L3053](../tools/abc/pyparsing.py#L3047-L3053) | 构造带分隔符的列表，默认使用逗号并省略分隔符。combine=True 时要求连续匹配，将分隔符和元素合并成单个词元。_Helper to define a delimited list of expressions - the delimiter defaults to ','.<br>By default, the list elements and delimiters can have intervening whitespace, and<br>comments, but this can be overridden by passing C{combine=True} in the constructor.<br>If C{combine} is set to C{True}, the matching tokens are returned as a single token<br>string, with the delimiters included; otherwise, the matching tokens are returned<br>as a list of tokens, with the delimiters suppressed. |
| [L3061-L3066](../tools/abc/pyparsing.py#L3061-L3066) | 先读整数确定后续表达式的个数，结果只保留对应数量的元素，省略计数本身。_Helper to define a counted list of expressions.<br>This helper defines a pattern of the form::<br>integer expr expr expr...<br>where the leading integer tells how many expr expressions follow.<br>The matched tokens returns the array of expr tokens as a list - the leading count token is suppressed. |
| [L3090-L3100](../tools/abc/pyparsing.py#L3090-L3100) | 按前一次的字面量再次匹配，可能匹配较长文本的前缀。需要比较完整结果时改用 matchPreviousExpr。不可与 packrat 同用。_Helper to define an expression that is indirectly defined from<br>the tokens matched in a previous expression, that is, it looks<br>for a 'repeat' of a previous expression.  For example::<br>first = Word(nums)<br>second = matchPreviousLiteral(first)<br>matchExpr = first + ":" + second<br>will match C{"1:1"}, but not C{"1:2"}.  Because this matches a<br>previous literal, will also match the leading C{"1:1"} in C{"1:10"}.<br>If this is not desired, use C{matchPreviousExpr}.<br>Do &#42;not&#42; use with packrat parsing enabled. |
| [L3107](../tools/abc/pyparsing.py#L3107) | 将嵌套词元 t 展平。_flatten t tokens |
| [L3116-L3127](../tools/abc/pyparsing.py#L3116-L3127) | 再次解析同一表达式并比较两次完整结果，因此 1 与 10 不相等。不可与 packrat 同用。_Helper to define an expression that is indirectly defined from<br>the tokens matched in a previous expression, that is, it looks<br>for a 'repeat' of a previous expression.  For example::<br>first = Word(nums)<br>second = matchPreviousExpr(first)<br>matchExpr = first + ":" + second<br>will match C{"1:1"}, but not C{"1:2"}.  Because this matches by<br>expressions, will &#42;not&#42; match the leading C{"1:1"} in C{"1:10"};<br>the expressions are evaluated first, and then compared, so<br>C{"1"} is compared with C{"10"}.<br>Do &#42;not&#42; use with packrat parsing enabled. |
| [L3142](../tools/abc/pyparsing.py#L3142) | 转义字符组中有特殊含义的脱字符、连字符和右方括号。_&#126;  escape these chars: ^-&#93; |
| [L3150-L3160](../tools/abc/pyparsing.py#L3150-L3160) | 根据空格分隔的文本或字符串列表构造备选项，有前缀冲突时先试较长者。支持忽略大小写，可用正则表达式优化，否则回退至 MatchFirst。_Helper to quickly define a set of alternative Literals, and makes sure to do<br>longest-first testing when there is a conflict, regardless of the input order,<br>but returns a C{L{MatchFirst}} for best performance.<br><br>Parameters:<br>- strs - a string of space-delimited literals, or a list of string literals<br>- caseless - (default=False) - treat all literals as caseless<br>- useRegex - (default=True) - as an optimization, will generate a Regex<br>object; otherwise, will generate a C{MatchFirst} object (if C{caseless=True}, or<br>if creating a C{Regex} raises an exception) |
| [L3194](../tools/abc/pyparsing.py#L3194) | 调试时对比原始候选字符串和转义后用竖线连接的正则表达式。_&#126; print (strs,"-&gt;", "&#124;".join( &#91; _escapeRegexChars(sym) for sym in symbols&#93; )) |
| [L3205](../tools/abc/pyparsing.py#L3205) | 如果前面的优化不可用，就直接使用 MatchFirst。_last resort, just use MatchFirst |
| [L3209-L3215](../tools/abc/pyparsing.py#L3209-L3215) | 根据键和值的匹配规则构造 Dict，自动组合 Group 与 ZeroOrMore。键中应隐藏标点，值中可以保留具名字段。_Helper to easily and clearly define a dictionary by specifying the respective patterns<br>for the key and value.  Takes care of defining the C{L{Dict}}, C{L{ZeroOrMore}}, and C{L{Group}} tokens<br>in the proper order.  The key pattern can include delimiting markers or punctuation,<br>as long as they are suppressed, thereby leaving the significant key text.  The value<br>pattern can include named results, so that the C{Dict} results can include named token<br>fields. |
| [L3219-L3231](../tools/abc/pyparsing.py#L3219-L3231) | 提取表达式匹配的原始文本，保留词元之间的空白。默认返回字符串，asString=False 时返回含原文和具名字段的 ParseResults。_Helper to return the original, untokenized text for a given expression.  Useful to<br>restore the parsed fields of an HTML start tag into the raw tag text itself, or to<br>revert separate tokens with intervening whitespace back to the original matching<br>input text. Simpler to use than the parse action C{L{keepOriginalText}}, and does not<br>require the inspect module to chase up the call stack.  By default, returns a<br>string containing the original parsed text.<br><br>If the optional C{asString} argument is passed as C{False}, then the return value is a<br>C{L{ParseResults}} containing any results names that were originally matched, and a<br>single token containing the original matched text from the input string.  So if<br>the expression passed to C{L{originalTextFor}} contains expressions with defined<br>results names, you must set C{asString} to C{False} if you want to preserve those<br>results name values. |
| [L3248-L3249](../tools/abc/pyparsing.py#L3248-L3249) | 解除 And 表达式的默认分组，即使其中仅有一项为空也适用。_Helper to undo pyparsing's default grouping of And expressions, even<br>if all but one are non-empty. |
| [L3252](../tools/abc/pyparsing.py#L3252) | 为常用位置匹配表达式提供简写常量。_convenience constants for positional expressions |
| [L3269-L3284](../tools/abc/pyparsing.py#L3269-L3284) | 用类似正则方括号的语法展开 Word 所需的字符集，支持单个字符、转义字符及连续范围，例如 &#91;0-9&#93; 展开为十个数字。_Helper to easily define string ranges for use in Word construction.  Borrows<br>syntax from regexp '&#91;&#93;' string range definitions::<br>srange("&#91;0-9&#93;")   -&gt; "0123456789"<br>srange("&#91;a-z&#93;")   -&gt; "abcdefghijklmnopqrstuvwxyz"<br>srange("&#91;a-z$_&#93;") -&gt; "abcdefghijklmnopqrstuvwxyz$_"<br>The input string must be enclosed in &#91;&#93;'s, and the returned string is the expanded<br>character set joined into a single string.<br>The values enclosed in the &#91;&#93;'s may be::<br>a single character<br>an escaped character with a leading backslash (such as &#92;- or &#92;&#93;)<br>an escaped hex character with a leading '&#92;x' (&#92;x21, which is a '!' character)<br>(&#92;0x## is also supported for backwards compatibility)<br>an escaped octal character with a leading '&#92;0' (&#92;041, which is a '!' character)<br>a range of any of the above, separated by a dash ('a-z', etc.)<br>any combination of the above ('aeiouy', 'a-zA-Z0-9_$', etc.) |
| [L3291-L3293](../tools/abc/pyparsing.py#L3291-L3293) | 创建限定匹配起始列的解析动作。_Helper method for defining parse actions that require matching at a specific<br>column in the input text. |
| [L3300-L3302](../tools/abc/pyparsing.py#L3300-L3302) | 创建返回固定字面值的解析动作，常用于 transformString 文本替换。_Helper method for common parse actions that simply return a literal value.  Especially<br>useful when used with C{L{transformString&lt;ParserElement.transformString&gt;}()}. |
| [L3308-L3311](../tools/abc/pyparsing.py#L3308-L3311) | 给带引号的字符串表达式绑定 removeQuotes，以移除外层引号。_Helper parse action for removing quotation marks from parsed quoted strings.<br>To use, add this parse action to quoted string using::<br>quotedString.setParseAction( removeQuotes ) |
| [L3315](../tools/abc/pyparsing.py#L3315) | 将匹配词元转为大写的解析动作。_Helper parse action to convert tokens to upper case. |
| [L3319](../tools/abc/pyparsing.py#L3319) | 将匹配词元转为小写的解析动作。_Helper parse action to convert tokens to lower case. |
| [L3323-L3325](../tools/abc/pyparsing.py#L3323-L3325) | 此方法已弃用。需要保留原始匹配文本时用 originalTextFor，旧方法会覆盖内层解析动作。_DEPRECATED - use new helper method C{L{originalTextFor}}.<br>Helper parse action to preserve original parsed text,<br>overriding any nested parse actions. |
| [L3335-L3336](../tools/abc/pyparsing.py#L3335-L3336) | 在解析动作内取得当前词元的结束位置。_Method to be called from within a parse action to determine the end<br>location of the parsed tokens. |
| [L3340](../tools/abc/pyparsing.py#L3340) | 沿调用栈向上查找，跳过参数适配函数，定位实际调用者。_search up the stack (through intervening argument normalizers) for correct calling routine |
| [L3351](../tools/abc/pyparsing.py#L3351) | 根据标签名构造开始和结束标签表达式的内部函数。_Internal helper to construct opening and closing tag expressions, given a tag name |
| [L3380](../tools/abc/pyparsing.py#L3380) | 用标签名生成 HTML 开始和结束标签的匹配规则。_Helper to construct opening and closing tag expressions for HTML, given a tag name |
| [L3384](../tools/abc/pyparsing.py#L3384) | 用标签名生成 XML 开始和结束标签的匹配规则。_Helper to construct opening and closing tag expressions for XML, given a tag name |
| [L3388-L3404](../tools/abc/pyparsing.py#L3388-L3404) | 用 withAttribute 校验 HTML 或 XML 开始标签的属性，避免同名标签误匹配。可传关键字参数或展开字典，后者适用于 class 等保留字。_Helper to create a validating parse action to be used with start tags created<br>with C{L{makeXMLTags}} or C{L{makeHTMLTags}}. Use C{withAttribute} to qualify a starting tag<br>with a required attribute value, to avoid false matches on common tags such as<br>C{&lt;TD&gt;} or C{&lt;DIV&gt;}.<br><br>Call C{withAttribute} with a series of attribute names and values. Specify the list<br>of filter attributes names and values as:<br>- keyword arguments, as in C{(align="right")}, or<br>- as an explicit dict with C{&#42;&#42;} operator, when an attribute name is also a Python<br>reserved word, as in C{&#42;&#42;{"class":"Customer", "align":"right"}}<br>- a list of name-value tuples, as in ( ("ns1:class", "Customer"), ("ns2:align","right") )<br>For attribute names with a namespace prefix, you must use the second form.  Attribute<br>names are matched insensitive to upper/lower case.<br><br>To verify that the attribute exists, but without specifying a value, pass<br>C{withAttribute.ANY_VALUE} as the value. |
| [L3425-L3449](../tools/abc/pyparsing.py#L3425-L3449) | 构造按优先级解析运算符的语法。baseExpr 是基本表达式，opList 分层列出运算符、操作数个数、结合方向和可选解析动作。_Helper method for constructing grammars of expressions made up of<br>operators working in a precedence hierarchy.  Operators may be unary or<br>binary, left- or right-associative.  Parse actions can also be attached<br>to operator expressions.<br><br>Parameters:<br>- baseExpr - expression representing the most basic element for the nested<br>- opList - list of tuples, one for each operator precedence level in the<br>expression grammar; each tuple is of the form<br>(opExpr, numTerms, rightLeftAssoc, parseAction), where:<br>- opExpr is the pyparsing expression for the operator;<br>may also be a string, which will be converted to a Literal;<br>if numTerms is 3, opExpr is a tuple of two expressions, for the<br>two operators separating the 3 terms<br>- numTerms is the number of terms for this operator (must<br>be 1, 2, or 3)<br>- rightLeftAssoc is the indicator whether the operator is<br>right or left associative, using the pyparsing-defined<br>constants C{opAssoc.RIGHT} and C{opAssoc.LEFT}.<br>- parseAction is the parse action to be associated with<br>expressions matching this operator expression (the<br>parse action tuple member may be omitted)<br>- lpar - expression for matching left-parentheses (default=Suppress('('))<br>- rpar - expression for matching right-parentheses (default=Suppress(')')) |
| [L3458](../tools/abc/pyparsing.py#L3458) | 给各级表达式设置带序号的调试名称。_.setName("expr%d" % i) |
| [L3474](../tools/abc/pyparsing.py#L3474) | 增加预检查以避免左递归。_try to avoid LR with this extra test |
| [L3504-L3523](../tools/abc/pyparsing.py#L3504-L3523) | 解析成对定界符形成的嵌套列表，默认使用圆括号。content 定义内部元素，ignoreExpr 默认忽略引号中的定界符。_Helper method for defining nested lists enclosed in opening and closing<br>delimiters ("(" and ")" are the default).<br><br>Parameters:<br>- opener - opening character for a nested list (default="("); can also be a pyparsing expression<br>- closer - closing character for a nested list (default=")"); can also be a pyparsing expression<br>- content - expression for items within the nested lists (default=None)<br>- ignoreExpr - expression for ignoring opening and closing delimiters (default=quotedString)<br><br>If an expression is not provided for the content argument, the nested<br>expression will capture all whitespace-delimited content between delimiters<br>as a list of separate values.<br><br>Use the C{ignoreExpr} argument to define expressions that may contain<br>opening or closing characters that should not be treated as opening<br>or closing characters for nesting, such as quotedString or a comment<br>expression.  Specify multiple expressions using an C{L{Or}} or C{L{MatchFirst}}.<br>The default is L{quotedString}, but if no expressions are to be ignored,<br>then pass C{None} for this argument. |
| [L3556-L3570](../tools/abc/pyparsing.py#L3556-L3570) | 识别由缩进划分的语句块。多个块共用 indentStack 追踪层级，indent 决定是否要求比当前层级更深的缩进。_Helper method for defining space-delimited indentation blocks, such as<br>those used to define block statements in Python source code.<br><br>Parameters:<br>- blockStatementExpr - expression defining syntax of statement that<br>is repeated within the indented block<br>- indentStack - list created by caller to manage indentation stack<br>(multiple statementWithIndentedBlock expressions within a single grammar<br>should share a common indentStack)<br>- indent - boolean indicating whether block must be indented beyond the<br>the current level; set to False for block of left-most statements<br>(default=True)<br><br>A valid block must contain at least one C{blockStatement}. |
| [L3599](../tools/abc/pyparsing.py#L3599) | 备选方案先用 FollowedBy 检查后方是否符合块内语句的语法。_&#126; FollowedBy(blockStatementExpr) + |
| [L3615](../tools/abc/pyparsing.py#L3615) | 常见注释语法容易写错，因此模块提供可复用的匹配规则。_it's easy to get these comment structures wrong - they're very common, so may as well make them available |
| [L3654](../tools/abc/pyparsing.py#L3654) | 为列名表达式设置调试名称 columns。_.setName("columns") |
| [L3656](../tools/abc/pyparsing.py#L3656) | 为表名表达式设置调试名称 tables。_.setName("tables") |
