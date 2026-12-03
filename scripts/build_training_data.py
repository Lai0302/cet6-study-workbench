#!/usr/bin/env python3
"""
Build public/training_data.json strictly grounded in:
  - 《就这样过英语六级》 (刘晓艳)
  - 《“爷爷”带你过六级 武林秘籍》 (刘晓艳)
"""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "public" / "training_data.json"


def build_data() -> dict:
    return {
        "meta": {
            "version": 1,
            "sources": [
                "《就这样过英语六级》（刘晓艳）",
                "《“爷爷”带你过六级 武林秘籍》（刘晓艳）",
            ],
            "quotes": [
                "不想满心遗憾，那就拼尽全力！",
                "优秀的人总是更努力翻山越岭！",
                "吃不了自律的苦，就要受平庸的罪。",
                "放弃只要一秒钟，而坚持要一辈子！",
                "全力以赴，才有资格说尽力！乾坤未定，你我皆是黑马！",
            ],
        },
        "writingTranslation": {
            "writingMap": "/assets/guides/writing_map-067.png",
            "translationMap": "/assets/guides/translation_map_clean.png",
            "principles": [
                {
                    "tag": "保底原则",
                    "title": "单词正确 + 语法正确（不犯低级错先稳过线）",
                    "points": [
                        "写作确保每个单词拼写无误，拿不准的词宁可换熟悉词。",
                        "翻译遇到不会写的词，用「上位词法 / 近义词法 / 解释法」替代，实在不会也要译出完整主谓宾。",
                        "简单句是一切句子的灵魂：一句话只能有一个谓语动词，其余动词变为非谓语（doing 主动 / done 被动 / to do 目的）。",
                    ],
                },
                {
                    "tag": "高分原则",
                    "title": "卷面整洁 · 语言最重要 · 句型多变 · 逻辑显化",
                    "points": [
                        "多用逻辑关系词串联上下句（as a result / nevertheless / moreover / in contrast）。",
                        "句型多变：被动语态、非谓语动词、主语/同位语/定语/状语从句、强调句、虚拟语气、倒装句——每种经典句型一篇作文用 1 次即可，避免堆砌。",
                        "时间分配：写作 30 分钟推荐 25 分钟写完，留 5 分钟提前预读听力选项！翻译 30 分钟推荐 25 分钟写完 + 5 分钟通读查时态与主谓一致。",
                    ],
                },
            ],
            "goldenSentences": [
                {
                    "id": "gs_passive",
                    "category": "四大基础 · 被动语态",
                    "badge": "第一段/翻译常用",
                    "formula": "Topic + has been widely considered / argued to be + adj./n. + by an increasing number of people.",
                    "usage": "中文出现「我们 / 人们 / 越来越多人 / 有人 / 无主语句」时，优先改写为英文被动语态。",
                    "exampleEn": "Mental health has been considered vital to children's growth by a growing number of parents.",
                    "exampleCn": "越来越多的家长认为，心理健康对孩子的成长至关重要。",
                    "insertSnippet": "It has been widely recognized that [核心话题] plays a vital role in our daily lives.",
                },
                {
                    "id": "gs_nonfinite",
                    "category": "四大基础 · 非谓语合并",
                    "badge": "拉长简单句",
                    "formula": "Main clause, doing (主动伴随/结果) / done (被动修饰) / to do (目的).",
                    "usage": "两句话主语一致时，保留一个作谓语，另一个变成非谓语动词，瞬间消除中式流水句。",
                    "exampleEn": "Many famous Chinese painters and calligraphers enjoy creating poems and paintings on fans, showcasing their artistic taste.",
                    "exampleCn": "中国许多著名画家和书法家喜欢在扇子上作诗绘画，展示其艺术品味。",
                    "insertSnippet": "This trend has transformed our way of life, bringing both convenience and new challenges.",
                },
                {
                    "id": "gs_subject_clause",
                    "category": "复合句 · It 形式主语从句",
                    "badge": "万能开头/亮观点",
                    "formula": "It is beyond dispute / self-evident / universally acknowledged / my argument that + 完整观点句.",
                    "usage": "几乎可以套在写作任何观点句之前用来拉长句子；一篇作文用 1–2 次即可。",
                    "exampleEn": "It is my argument that the method and motivation of learning are far more important than learning itself.",
                    "exampleCn": "我认为学习的方法和动机远比学习本身更重要。",
                    "insertSnippet": "It is beyond dispute that [你的核心观点] deserves our utmost attention in contemporary society.",
                },
                {
                    "id": "gs_appositive",
                    "category": "复合句 · 同位语从句",
                    "badge": "第二段论证神句",
                    "formula": "The fact / view that + [现象/论据] + demonstrates / indicates that + [结论].",
                    "usage": "用一个完整句子解释 fact / view / idea，自然承接原因分析或引出措施。",
                    "exampleEn": "The fact that flowers in the greenhouse cannot withstand storms shows that parents should not overprotect their children.",
                    "exampleCn": "温室里的花朵不能经受风雨，这个事实表明父母不应该过度保护孩子。",
                    "insertSnippet": "The fact that [普遍现象] clearly indicates that we must take practical steps to improve ourselves.",
                },
                {
                    "id": "gs_attributive",
                    "category": "复合句 · which 非限制性定语从句",
                    "badge": "因果衔接加分",
                    "formula": "Main clause, which + enables / contributes to / makes + [深层影响].",
                    "usage": "用逗号 + which 指代前文整件事的结果或评价，写译通吃！",
                    "exampleEn": "With the booming of China's economy, the number of people learning Chinese increases rapidly, which makes Chinese one of the most popular languages in the world.",
                    "exampleCn": "随着中国经济的蓬勃发展，学汉语的人数迅速增加，使汉语成为世界上最受欢迎的语言之一。",
                    "insertSnippet": "Developing this habit builds resilience, which will undoubtedly benefit us in our future study and career.",
                },
                {
                    "id": "gs_emphasis",
                    "category": "三大经典 · 强调句",
                    "badge": "首段/尾段必杀技",
                    "formula": "It is / was + [被强调的主语/状语/宾语] + that / who + 句子其余部分.",
                    "usage": "晓艳强烈推荐放在第一段或最后一段第一句，突出核心主旨，考官一眼加分。",
                    "exampleEn": "It is in a competitive international environment that nothing is more important than self-reliance.",
                    "exampleCn": "在国际竞争环境下，没有什么比自强更重要的了。",
                    "insertSnippet": "It is through persistent effort and independent thinking that we can truly stand out from the crowd.",
                },
                {
                    "id": "gs_subjunctive_if",
                    "category": "三大经典 · if 虚拟语气",
                    "badge": "正反论证利器",
                    "formula": "If + 主语 + did / were ..., 主语 + would / could + do ...（反面假设）",
                    "usage": "第二段写不出来时，立刻用反面假设虚拟语气凑字数 + 拔高句式档次！",
                    "exampleEn": "If most youngsters failed to be confident, they would achieve nothing until the end of their lives.",
                    "exampleCn": "如果大多数年轻人都没有自信，他们一生都将一事无成。",
                    "insertSnippet": "If we ignored the significance of [主题词], we would inevitably fall behind in this fast-changing era.",
                },
                {
                    "id": "gs_subjunctive_urgent",
                    "category": "三大经典 · 建议类虚拟语气",
                    "badge": "第三段措施首句",
                    "formula": "It is necessary / urgent / essential that + [主体] + (should) take immediate measures to ...",
                    "usage": "专为作文第三段提出建议与措施打造，语法零风险且高级感拉满。",
                    "exampleEn": "It is necessary that universities should take urgent measures to attach importance to the mental health of college students.",
                    "exampleCn": "大学采取紧急措施关注大学生心理问题是非常必要的。",
                    "insertSnippet": "Therefore, it is urgent that both individuals and society should take effective measures to address this issue.",
                },
                {
                    "id": "gs_inv_neg",
                    "category": "三大经典 · 否定词置首倒装",
                    "badge": "结尾升华/警示",
                    "formula": "Under no circumstances / Never / Not only + 助动词/情态动词 + 主语 + 动词原形 ...",
                    "usage": "把否定词（Under no circumstances / Not only / Seldom）提至句首，后面用一般疑问句语序。",
                    "exampleEn": "Under no circumstances can the public fail to pour attention into the issue of pollution.",
                    "exampleCn": "人们在任何情况下都不能忽视污染这个问题。",
                    "insertSnippet": "Under no circumstances should we underestimate the profound influence of [核心话题] on our growth.",
                },
                {
                    "id": "gs_inv_so",
                    "category": "三大经典 · So...that... 倒装",
                    "badge": "形容词秒变满分句",
                    "formula": "So + adj./adv. + be/助动词 + 主语 + that + 结果从句.",
                    "usage": "只要句子里有形容词/副词（crucial / vital / influential），就能秒改成 So 倒装句！",
                    "exampleEn": "So crucial are bicycles in our daily life that they make our life more convenient.",
                    "exampleCn": "自行车在我们日常生活中如此重要，以至于让我们的生活更加便捷。",
                    "insertSnippet": "So crucial is [核心能力] in modern society that it lays a solid foundation for personal success.",
                },
                {
                    "id": "gs_inv_only",
                    "category": "三大经典 · Only + 状语倒装",
                    "badge": "全文收尾绝杀句",
                    "formula": "Only in this way / Only when ... + can / will + 主语 + 动词原形 ...",
                    "usage": "放在第三段最后一句喊口号/总结措施，几乎适配 90% 六级议论文！",
                    "exampleEn": "Only in this way could the problem be resolved.",
                    "exampleCn": "只有通过这种方式，这个问题才能得到解决。",
                    "insertSnippet": "Only in this way can we embrace a brighter and more fulfilling future.",
                },
                {
                    "id": "gs_inv_as",
                    "category": "三大经典 · as 让步倒装",
                    "badge": "图表/名言首段",
                    "formula": "Adj. / Adv. / Noun(无冠词) + as + 主语 + 谓语, 主句 ...",
                    "usage": "图表或名言看似简单实则深刻时，开篇直接拍出这句！注意名词前绝不加冠词。",
                    "exampleEn": "Simple as the drawing seems, the meaning behind it is far-reaching.",
                    "exampleCn": "这幅图看起来很简单，但是其背后的含义却很深远。",
                    "insertSnippet": "Simple as this saying appears, the wisdom behind it is profoundly far-reaching.",
                },
            ],
            "logicConnectors": [
                {"group": "表示因果（原因）", "words": "because, in that, since, because of, due to, owing to, thanks to"},
                {"group": "表示因果（结果）", "words": "therefore, thus, hence, thereby, consequently, as a result / consequence"},
                {"group": "表示递进 / 并列", "words": "in addition, moreover, furthermore, besides, likewise, simultaneously, in the meanwhile"},
                {"group": "表示转折 / 对比", "words": "however, nevertheless, by contrast, conversely, on the contrary, whereas, while"},
                {"group": "表示让步", "words": "despite, in spite of, although, even though, granted that, there is no denying that"},
                {"group": "表示总结 / 结尾", "words": "in conclusion, all in all, on the whole, to sum up, in a word, overall"},
            ],
            "templates": [
                {
                    "id": "tpl_arg",
                    "name": "一般议论文（考查最多）",
                    "desc": "三段式黄金结构：引出话题亮观点 → 原因分析/正反举例 → 总结措施喊口号",
                    "skeleton": (
                        "[第一段：引出话题 + 个人观点]\n"
                        "Nowadays, [抄题干首句或引出热点现象]. From my perspective, it is beyond dispute that [明确表达你的核心观点].\n\n"
                        "[第二段：原因分析 + 举例/正反论证]\n"
                        "Several compelling factors account for this view. To begin with, [原因一：对个人竞争力/成长的好处], which enables us to adapt to a rapidly changing world. Moreover, [原因二：具体举例或展开]. For instance, [用 2 句话写具体例子]. Conversely, if we failed to [反面假设虚拟语气], we would inevitably miss valuable opportunities.\n\n"
                        "[第三段：总结句 + 具体措施 + 喊口号]\n"
                        "In conclusion, [重申核心观点]. Therefore, it is urgent that both individuals and schools should take practical measures to [具体措施]. Only in this way can we embrace a more fulfilling future."
                    ),
                },
                {
                    "id": "tpl_quote",
                    "name": "名言哲理型议论文",
                    "desc": "开篇点题释义 → 第二段经典举例论证 → 第三段总结呼吁",
                    "skeleton": (
                        "[第一段：引用名言 + 点明深意]\n"
                        "Simple as the saying \"[引用题目名言]\" seems, the wisdom behind it is far-reaching. It reminds us that [提炼核心哲理与个人观点].\n\n"
                        "[第二段：道理解释 + 举例论证]\n"
                        "There are convincing reasons why this mindset matters. On the one hand, [分论点一]. On the other hand, [分论点二]. Take [具体人物或身边大学生例子] as a case in point: [2-3句描述例子经过与结果]. This vividly illustrates that [总结例子告诉我们什么].\n\n"
                        "[第三段：重申观点 + 发出倡议]\n"
                        "All in all, [升华总结名言价值]. It is high time that we put this philosophy into daily practice so as to discover who we truly want to become."
                    ),
                },
                {
                    "id": "tpl_chart",
                    "name": "图表作文",
                    "desc": "首段客观描述趋势并总结中心 → 二段剖析原因 → 三段展望或提建议",
                    "skeleton": (
                        "[第一段：描述图表 + 总结中心]\n"
                        "As is vividly illustrated in the chart, [描述图表核心变化趋势，如 a dramatic rise from X to Y between Year A and Year B]. This striking trend clearly reflects that [归纳图表中心含义].\n\n"
                        "[第二段：分析原因或影响]\n"
                        "A multitude of factors contribute to this phenomenon. First and foremost, [经济/科技/政策推动原因]. In addition, [大众观念/个人追求原因], which further accelerates this shift.\n\n"
                        "[第三段：重申观点 + 措施/展望]\n"
                        "In summary, this trend carries profound significance for our society. Therefore, it is advisable that relevant authorities and individuals work together to channel this momentum in a healthy and sustainable direction."
                    ),
                },
                {
                    "id": "tpl_letter",
                    "name": "书信应用文",
                    "desc": "标准格式：称呼 → 问候+目的 → 主体按要求写 → 感谢期待 → 落款",
                    "skeleton": (
                        "Dear Sir or Madam,\n\n"
                        "[第一段：自我介绍/问候 + 写作目的]\n"
                        "I am writing to [表明写信目的：express my sincere suggestions / apply for ... / share my views on ...].\n\n"
                        "[第二段：按题干要点分条阐述]\n"
                        "To begin with, [要点一及理由]. Furthermore, [要点二及具体建议], which will greatly enhance the overall experience.\n\n"
                        "[第三段：表示感谢 + 期待回信]\n"
                        "Thank you for your time and kind consideration. I would appreciate it if you could take my suggestions into account, and I look forward to your early reply.\n\n"
                        "Yours sincerely,\n"
                        "Li Ming"
                    ),
                },
            ],
            "writingChecklist": [
                "字数控制在 150–200 词（最佳区间 165–190 词）",
                "若题目要求以给定句开头，首句已一字不差抄写",
                "已检查第三人称单数、时态统一与名词单复数（保底不扣硬伤分）",
                "全文至少用到 2–3 组逻辑连接词（To begin with / Moreover / In conclusion）",
                "全文自然融入了 2–3 种高级句型（被动 / It 主语从句 / 强调 / 倒装 / 虚拟）",
            ],
            "writingPrompts": [
                {
                    "id": "wp_wulin_wilderness",
                    "badge": "武林秘籍 · 预测押题",
                    "title": "人生是旷野，而不是轨道（职业规划）",
                    "directions": "Directions: For this part, you are allowed 30 minutes to write an essay that begins with the sentence \"Thinking of life as a wilderness, not a track, changes how we plan our careers.\" Consider both sides of this perspective. You can make comments, cite examples or use your personal experiences to develop your essay. You should write at least 150 words but no more than 200 words.",
                    "requiredOpening": "Thinking of life as a wilderness, not a track, changes how we plan our careers.",
                    "outline": [
                        "第一段：抄写给定首句 + 辩证亮观点（既承认旷野思维带来自由，也强调要与清晰目标平衡）。",
                        "第二段：分析流行原因（世界变化快、社媒榜样多元、价值观转向幸福与意义）+ 提出“带地图走旷野”的平衡做法与跨界举例（如工科生辅修设计）。",
                        "第三段：In conclusion 总结升华，将探索与目标融合，发现真正想成为的自己。",
                    ],
                    "modelParagraphs": [
                        {
                            "en": "Thinking of life as a wilderness, not a track, changes how we plan our careers. While this mindset brings freedom, I believe balancing it with clear purpose is the wisest approach.",
                            "cn": "把人生看作一片旷野而非一条轨道，改变了我们规划职业的方式。虽然这种心态带来了自由，但我认为将其与清晰的目标相结合才是最明智的做法。",
                        },
                        {
                            "en": "Several factors explain its growing appeal. Firstly, in a fast-changing world, rigid plans often quickly become outdated. Exploring different paths, such as undertaking internships in various fields, helps to develop adaptable skills. Secondly, social media showcases a variety of success stories, inspiring young people to seek out a life of their own rather than following in the footsteps of previous generations. Finally, shifting personal values mean many now prioritize happiness and purpose over mere stability. Given this, career planning should resemble navigating with a map in the wilderness: guiding yet flexible. We can set a broad direction while remaining open to unforeseen opportunities. For example, an engineering student might also study design, potentially opening doors to more creative roles. Such deliberate, smaller choices often build a more fulfilling journey.",
                            "cn": "有几个因素解释了它日益增长的吸引力。首先，在快速变化的世界里，死板的计划往往很快过时；探索不同路径（如在不同领域实习）有助于培养适应性技能。其次，社交媒体展示了各种成功故事，激励年轻人寻找属于自己的人生，而不是追随前人的脚步。最后，个人价值观的转变意味着许多人如今更看重幸福与意义，而非单纯的稳定。鉴于此，职业规划应该像带着地图在旷野中穿行：有指引又灵活。例如，一名工科学生也可以学习设计，为更具创造性的岗位打开大门。",
                        },
                        {
                            "en": "In conclusion, life is indeed a vast wilderness. Our future careers should therefore blend exploration with purpose, allowing us to discover not just who we can be, but who we truly want to become.",
                            "cn": "总之，人生确实是一片广阔的旷野。因此，我们未来的职业规划应将探索与目标融为一体，不仅让我们发现自己能成为什么样的人，更让我们发现自己真正想成为什么样的人。",
                        },
                    ],
                },
                {
                    "id": "wp_2024_06_3",
                    "badge": "2024年6月 第3套真题",
                    "title": "培养自主学习能力对个人发展越来越重要",
                    "directions": "Directions: For this part, you are allowed 30 minutes to write an essay that begins with the sentence \"Nowadays, cultivating independent learning ability is becoming increasingly crucial for personal development.\" You can make statements, cite examples or use your personal experiences to develop your essay. You should write at least 150 words but no more than 200 words. You should copy the sentence given in quotes at the beginning of your essay.",
                    "requiredOpening": "Nowadays, cultivating independent learning ability is becoming increasingly crucial for personal development.",
                    "outline": [
                        "第一段：抄写首句 + 用 which 非限制性定语从句阐明自主学习能力的核心作用（适应新环境、应对挑战）。",
                        "第二段：三点展开——To begin with（增强社会竞争力脱颖而出）、What's more（学习新知识并付诸实践）、At last（磨炼耐心、毅力与勤奋）。",
                        "第三段：As a consequence 总结好处众多，用 While 让步句收尾：虽然耗时且伴随失败，但它是适应任何环境的利器。",
                    ],
                    "modelParagraphs": [
                        {
                            "en": "Nowadays, cultivating independent learning ability is becoming increasingly crucial for personal development. Independent learning ability is an important skill, which can help people better adapt to new environments and cope with various challenges.",
                            "cn": "如今，培养自主学习能力对个人发展变得越来越重要。自主学习能力是一项重要的技能，它可以帮助人们更好地适应新环境，应对各种挑战。",
                        },
                        {
                            "en": "To begin with, social competition is more and more fierce now, and the improvement of independent learning ability can increase people's competitiveness and assist them in standing out from many competitors. It can be seen that the cultivation of independent learning ability plays a very important role in the development of individuals. What's more, cultivating the ability of independent learning will enable people to learn more new knowledge and put it into practice. At last, the ability to learn independently is an effective way to develop patience, perseverance and diligence.",
                            "cn": "首先，如今社会竞争越来越激烈，自主学习能力的提高可以增强人们的竞争力，帮助他们从众多竞争对手中脱颖而出。由此可见，自主学习能力的培养对个体发展起着非常重要的作用。此外，培养自主学习能力能使人们学到更多新知识并付诸实践。最后，自主学习能力是培养耐心、毅力和勤奋的有效途径。",
                        },
                        {
                            "en": "As a consequence, the benefits of developing the ability to learn independently are numerous. While the process can be time-consuming and fraught with failures, the skill is a powerful tool for adapting to any situation.",
                            "cn": "因此，培养自主学习能力的好处是很多的。虽然这个过程可能很耗时且充满失败，但这项技能是适应任何情况的有力工具。",
                        },
                    ],
                },
                {
                    "id": "wp_2023_06_1",
                    "badge": "2023年6月 第1套真题",
                    "title": "心理健康需要像身体健康一样得到重视",
                    "directions": "Directions: For this part, you are allowed 30 minutes to write an essay that begins with the sentence \"Today there is a growing awareness that mental well-being needs to be given as much attention as physical health.\" You can make comments, cite examples or use your personal experiences to develop your essay. You should write at least 150 words but no more than 200 words.",
                    "requiredOpening": "Today there is a growing awareness that mental well-being needs to be given as much attention as physical health.",
                    "outline": [
                        "第一段：抄写首句 + 指出这一趋势意味着人们对“健康”有了更深理解。",
                        "第二段：三层递进——First（心理健康促进身体健康与免疫力）、Second（帮助应对压力与挑战，赢得人际支持）、In addition（减少社会心理冲突，助力和谐社会）。",
                        "第三段：All in all 总结心理健康深远影响，呼吁深思如何提升心理健康。",
                    ],
                    "modelParagraphs": [
                        {
                            "en": "Today there is a growing awareness that mental well-being needs to be given as much attention as physical health. This trend indicates that people now have a deeper understanding of \"health\".",
                            "cn": "如今，人们越来越意识到心理健康需要像身体健康一样得到重视。这一趋势表明，人们现在对“健康”有了更深的理解。",
                        },
                        {
                            "en": "First, mental health contributes significantly to physical health. It can help regulate our bodily functions, boost our immunity and reduce our risk of getting sick. Those who are sick also benefit enormously from having a positive mental state, as they recover faster than those who have mental problems. Second, mental health is a powerful tool helping us deal with all kinds of pressure and challenges. A mentally healthy person is usually optimistic, popular among friends and colleagues, and more likely to succeed in stressful situations. In addition, if everybody enjoys a healthy state of mind, our society will witness fewer psychological conflicts, which is vital for building a harmonious society.",
                            "cn": "首先，心理健康对身体健康大有裨益，它能调节身体机能、增强免疫力并降低患病风险。其次，心理健康是应对各种压力和挑战的强大工具；心态健康的人往往更乐观，也更容易在压力下成功。此外，如果人人拥有健康心态，社会心理冲突将大大减少，这对构建和谐社会至关重要。",
                        },
                        {
                            "en": "All in all, mental health has a profound influence on our overall well-being. Knowing its importance is not enough; we should ponder how to improve it.",
                            "cn": "总而言之，心理健康对我们的整体福祉有着深远影响。光知道它的重要性是不够的，我们应当深思如何去提升它。",
                        },
                    ],
                },
                {
                    "id": "wp_2021_12_1",
                    "badge": "2021年12月 第1套真题",
                    "title": "年轻人难以辨别网络虚假信息（现象+措施）",
                    "directions": "Directions: For this part, you are allowed 30 minutes to write an essay related to the short passage given below. In your essay, you are to comment on the phenomenon described in the passage and suggest measures to address the issue. You should write at least 150 words but no more than 200 words.\n\nYoung people spend a lot of time on the Internet. However, they are sometimes unable to recognize false information on the Internet, judge the reliability of online information sources, or tell real news stories from fake ones.",
                    "requiredOpening": "",
                    "outline": [
                        "第一段：科技进步背景引出年轻人上网热潮，指出年轻人易被网络虚假信息误导的现象。",
                        "第二段：紧扣题干 suggest measures，提出三条实操措施（独立思考不轻信、不造谣传谣共建可信网络、遇困惑咨询权威渠道）。",
                        "第三段：In a word 总结，年轻人尚在成长，借助多方引导终能炼就明辨真伪的能力。",
                    ],
                    "modelParagraphs": [
                        {
                            "en": "With the rapid advance of science and technology, surfing the Internet has become a popular trend among the young. There are so many online information sources. For my part, young people are sometimes unable to recognize false information on the Internet, and thus they are easily misled by it.",
                            "cn": "随着科学技术的迅速发展，上网在年轻人中已成为流行趋势。网络信息来源繁多；就我而言，年轻人有时无法识别虚假信息，因而极易被误导。",
                        },
                        {
                            "en": "To avoid being misled by false information, we need to take effective measures. To begin with, do not trust any online information without thinking. Some false information may seem true, yet it makes no sense, and a thinking mind can rule it out easily. In addition, we should do our part to ensure a trustworthy Internet environment by not spreading groundless stories. What's more, if we feel confused by anything online, we should avoid speculating based on insufficient knowledge; under these circumstances, consulting authorities is a much better option.",
                            "cn": "为避免被虚假信息误导，我们需要采取有效措施。首先，不要不假思索地轻信任何网络信息。其次，我们应尽己之力维护可信网络环境，不散布无根据谣言。而且，若对网络信息存疑，应避免凭有限知识臆测，咨询权威官方机构是更好的选择。",
                        },
                        {
                            "en": "In a word, being young, we are still developing a sharp awareness of right and wrong. As long as society and elders guide us patiently, we will gradually excel at telling real news stories from fake ones.",
                            "cn": "总之，正因为年轻，我们仍在培养是非意识。只要社会与长辈耐心引导，我们终将擅长辨别真假新闻。",
                        },
                    ],
                },
                {
                    "id": "wp_2020_09_1",
                    "badge": "2020年9月 第1套真题",
                    "title": "名言哲理：值得做的事就值得做好",
                    "directions": "Directions: For this part, you are allowed 30 minutes to write an essay on the saying \"What is worth doing is worth doing well.\" You should write at least 150 words but no more than 200 words.",
                    "requiredOpening": "",
                    "outline": [
                        "第一段：从都市忙碌生活切入，自然引出名言并抛出设问。",
                        "第二段：两方面论证（遵循内心带来巨大满足感 + 带来意想不到的成就）+ 爱迪生专注实验的例子。",
                        "第三段：Therefore 呼吁从琐事中抽身，专注把值得做的事做到极致。",
                    ],
                    "modelParagraphs": [
                        {
                            "en": "Nowadays, the hustle and bustle of city life keeps us always on the go. We seem to be accustomed to having a pile of to-do lists. Then, the saying \"What is worth doing is worth doing well\" suddenly got through to me, and I couldn't help asking myself: \"Did I do everything well?\"",
                            "cn": "如今，都市生活的喧嚣让我们总是奔波不停，似乎习惯了堆积如山的待办清单。此时，“值得做的事就值得做好”这句话突然触动了我，令我不禁自问：“我把每件事都做好了吗？”",
                        },
                        {
                            "en": "The answer is no. Some trivial tasks merely stole my time and energy, so it is time to focus on doing what truly matters and doing it well. On the one hand, worthwhile endeavors reflect our inner voice; once accomplished well, they generate tremendous satisfaction and fulfillment. On the other hand, doing them well brings unexpected breakthroughs. Thomas Edison did not mean to be a celebrity at the beginning, yet his wholehearted devotion to experiments made him a world-famous inventor.",
                            "cn": "答案是否定的。许多琐事只是偷走了时间与精力，因此是时候专注于真正值得做的事并把它做好。一方面，值得做的事呼应我们的内心，做好后会带来极大成就感；另一方面，它能带来意想不到的成果，正如爱迪生对实验的全心投入成就了一代发明家。",
                        },
                        {
                            "en": "Therefore, from now on, step away from piling matters, do what we believe is worth doing and do it well, and see how much more we will gain from life.",
                            "cn": "因此，从现在起，从堆积如山的琐事中抽身，认真做好值得做的事，你会发现人生的丰厚回报。",
                        },
                    ],
                },
            ],
            "translationRules": {
                "differences": [
                    {
                        "title": "1. 汉语重意合，英语重形合",
                        "desc": "英语必须有严格的主谓结构（主语通常是动作发出者，如“北京下雨了”要写 It is raining in Beijing，不能写 Beijing is raining），并且必须显式写出逻辑连接词、时态与语态。",
                    },
                    {
                        "title": "2. 汉语多主动，英语多被动",
                        "desc": "中文泛指主语（“人们/大家/我们”）或无主语句（“建议政府采取措施”），译成英文首选被动语态或 It 形式主语（It must be pointed out that... / The government should be advised to...）。",
                    },
                    {
                        "title": "3. 汉语多短句，英语多长句",
                        "desc": "不要把中文逗号逐个断成零碎小短句！学会用「非谓语动词 (doing/done)」「并列连词」「定语从句 (which/who)」把同一主语的多句合译为高级长句。",
                    },
                ],
                "steps": [
                    "第一步：以意群为单位通读句子，确定全句的「时态」（历史用过去时、客观现状用一般现在时、近年来/一直沿用至今用现在完成时）与「语态」。",
                    "第二步：先抓句子「主干」（主谓宾），非主干修饰成分统统放进「定语」或「状语」（with 伴随 / 介词短语 / 分词）。",
                    "第三步：每译完一句就斟酌与上下句的逻辑关系，主动补足逻辑连接词（although / therefore / in addition / meanwhile），并通读查主谓一致与单复数！",
                ],
                "pitfalls": [
                    "绝对禁止 although / though 与 but 连用；because 与 so 连用！",
                    "中国朝代前必须加 the（the Zhou Dynasty / the Tang Dynasty）；专有名词实词首字母全部大写。",
                    "遇到生僻文化词（如“拜天地”“农村包围城市”）别死磕：先看括号是否给词，未给词时果断用上位词或浅白解释保住主谓宾！",
                ],
            },
            "translationTasks": [
                {
                    "id": "tr_wulin_hainan",
                    "badge": "武林秘籍 · 预测押题",
                    "title": "海南自由贸易港（生态与开放协同）",
                    "chinese": "海南自由贸易港（Hainan Free Trade Port）是中国新时代对外开放的重要门户。它不仅致力于打造国际化营商环境与贸易枢纽，更凭借其得天独厚的热带海岛风光，发展成为世界知名的国际旅游消费中心。在这里，游客不仅能享受阳光沙滩与湛蓝海水，还可以体验独特的黎族苗族少数民族文化。与此同时，海南在发展进程中始终恪守生态优先原则，全力守护珍贵的热带雨林与海洋生态系统，探索一条绿色与开放协同发展之路。",
                    "keywords": [
                        {"cn": "重要门户", "en": "a crucial gateway"},
                        {"cn": "新时代对外开放", "en": "China's opening-up in the new era"},
                        {"cn": "致力于", "en": "be committed to (doing)"},
                        {"cn": "营商环境", "en": "international business environment"},
                        {"cn": "贸易枢纽", "en": "a global trade hub"},
                        {"cn": "得天独厚的热带海岛风光", "en": "unique tropical island landscape"},
                        {"cn": "世界知名的", "en": "world-renowned"},
                        {"cn": "黎族苗族少数民族文化", "en": "distinctive cultures of the Li and Miao ethnic minorities"},
                        {"cn": "恪守生态优先原则", "en": "uphold the principle of ecological conservation as a top priority"},
                        {"cn": "热带雨林与海洋生态系统", "en": "tropical rainforests and marine ecosystems"},
                    ],
                    "sentenceHints": [
                        "句1：主干为“海南自由贸易港是重要门户”，用一般现在时 stands as / serves as。",
                        "句2：用 not only ... but also ... 衔接“打造营商环境与枢纽”和“凭借风光发展成旅游消费中心”，注意 be committed to 后接动名词。",
                        "句3：主语为 visitors，用 while also immersing themselves in... 连接两项体验，避免重复 not only。",
                        "句4：用现在完成时 has consistently upheld 体现“始终恪守”，后接 dedicating all efforts to... 和 thereby charting a course for... 分词作结果状语。",
                    ],
                    "refHigh": "The Hainan Free Trade Port stands as a crucial gateway for China's opening-up in the new era. It is committed not only to fostering an international business environment and building a global trade hub, but also to capitalizing on its unique tropical island landscape to develop into a world-renowned center for tourism and consumption. Here, visitors can bask on sunny beaches and in clear blue seas, while also immersing themselves in the distinctive cultures of the Li and Miao ethnic minorities. Throughout its development, Hainan has consistently upheld the principle of ecological conservation as a top priority, dedicating all efforts to protecting its precious tropical rainforests and marine ecosystems, thereby charting a course for development that harmonizes environmental sustainability with economic openness.",
                    "refBasic": "The Hainan Free Trade Port is an important gateway for China's opening-up in the new era. It not only works hard to build an international business environment and trade center, but also uses its unique tropical island scenery to become a world-famous international center for tourism and consumption. Here, tourists can enjoy sunny beaches and clear blue seas, and they can also experience the unique cultures of the Li and Miao ethnic minorities. At the same time, Hainan has always put ecological protection first during its development, making every effort to protect its precious tropical rainforests and marine ecosystems and exploring a path of green and open development.",
                },
                {
                    "id": "tr_2024_06_1",
                    "badge": "2024年6月 第1套真题",
                    "title": "中国传统婚礼习俗",
                    "chinese": "中国的传统婚礼习俗历史悠久，从周朝开始就逐渐形成了一套完整的婚礼仪式，有些一直沿用至今。如今的中式婚礼习俗已有很大变化，但婚礼庆典仍然十分隆重。婚礼场地经过精心装饰，以象征喜庆（jubilance）的红色为主色调，摆放着许多祝愿新人幸福的物件。在婚礼上，新人要拜天地（bow to Heaven and Earth）、拜父母和相互对拜，然后设宴招待宾客，并向宾客敬酒致谢。今天，许多年轻人依然钟情于传统的中式婚礼，体验独特而美好的中国式浪漫。",
                    "keywords": [
                        {"cn": "传统婚礼习俗", "en": "traditional Chinese wedding customs"},
                        {"cn": "一套完整的婚礼仪式", "en": "a complete set of ceremonial rituals"},
                        {"cn": "周朝", "en": "the Zhou Dynasty"},
                        {"cn": "沿用至今", "en": "have been maintained to this day"},
                        {"cn": "十分隆重", "en": "a very grand occasion"},
                        {"cn": "婚礼场地", "en": "the wedding venue"},
                        {"cn": "新人", "en": "the new couple (勿译 new people!)"},
                        {"cn": "拜父母", "en": "pay respects to their parents"},
                        {"cn": "设宴招待宾客", "en": "host a banquet for the guests"},
                        {"cn": "敬酒致谢", "en": "offer a toast to express their gratitude"},
                    ],
                    "sentenceHints": [
                        "句1：用 gradually forming... 非谓语 + some of which have been maintained to this day（现在完成被动）合译三短句。",
                        "句2：转折关系用 although 或 but 二选一，千万别 although...but 连用！",
                        "句3：主干 The wedding venue is carefully decorated，后面两个分句可用 with 伴随状语（with red as the main color to symbolize jubilance, and with many objects placed...）。",
                        "句4：主语 the new couple（作单数或复数保持一致），用并列动词短语串联五大仪式动作。",
                        "句5：用不定式 to experience... 表目的，注意“钟情于”可用 are still passionate about / fond of。",
                    ],
                    "refHigh": "Traditional Chinese wedding customs have a long history, gradually forming a complete set of ceremonial rituals since the Zhou Dynasty, some of which have been maintained to this day. Nowadays, although Chinese wedding conventions have changed a lot, the wedding ceremony is still a very grand occasion. The wedding venue is carefully decorated, with red as the main color to symbolize jubilance, and with many objects placed to wish the new couple well-being. During the wedding ceremony, the new couple bows to Heaven and Earth, pays respects to their parents, performs mutual bows to each other, hosts a banquet for the guests, and offers a toast to the guests to express their gratitude. Today, many young people are still passionate about traditional Chinese weddings to experience the unique and beautiful Chinese romance.",
                    "refBasic": "Traditional Chinese wedding customs have a long history. Since the Zhou Dynasty, they have gradually formed a complete set of wedding rituals, and some of them are still kept today. Nowadays, Chinese wedding customs have changed a lot, but the wedding ceremony is still very grand. The wedding venue is carefully decorated with red as the main color to symbolize jubilance, and many objects are placed there to wish the new couple happiness. At the wedding, the new couple bows to Heaven and Earth, pays respects to their parents, bows to each other, hosts a banquet for the guests, and toasts the guests to thank them. Today, many young people still love traditional Chinese weddings to experience the unique and beautiful Chinese romance.",
                },
                {
                    "id": "tr_2023_12_1",
                    "badge": "2023年12月 第1套真题",
                    "title": "中国人口老龄化与社会保障",
                    "chinese": "随着经济与社会的发展，中国人口结构发生了显著变化，逐渐步入老龄化社会。中国老年人口将持续增加，人口老龄化趋势将更加明显。为了应对人口老龄化带来的种种挑战，国家正积极采取措施，加大对养老的支持。通过改革社会保障（social security）制度，政府不断增加社会保障经费，逐步扩大社会保障制度覆盖范围，使更多老年人受益。政府还鼓励各种社会团体为老年人提供服务。在政府和社会团体的共同努力下，老年人将生活得更加幸福。",
                    "keywords": [
                        {"cn": "随着经济与社会的发展", "en": "With the development of economy and society"},
                        {"cn": "人口结构", "en": "China's population structure"},
                        {"cn": "显著变化", "en": "notable / significant changes (复数)"},
                        {"cn": "老龄化社会", "en": "an aging society"},
                        {"cn": "应对种种挑战", "en": "cope with / meet various challenges"},
                        {"cn": "正积极采取措施", "en": "is taking positive measures (进行时)"},
                        {"cn": "改革社会保障制度", "en": "by reforming the social security system"},
                        {"cn": "覆盖范围", "en": "coverage"},
                        {"cn": "各种社会团体", "en": "all kinds of social groups"},
                        {"cn": "在……共同努力下", "en": "with the joint efforts of"},
                    ],
                    "sentenceHints": [
                        "句1：With the development of... 作状语，“显著变化”用复数 changes，“逐渐步入”用 making China enter an aging society gradually。",
                        "句2：用一般将来时 will continue to increase 和 will become more obvious。",
                        "句3：注意“正积极采取措施”必须用现在进行时 is taking positive measures！前面用 In order to cope with... 表目的。",
                        "句4：by reforming... 作方式状语（by 后动词务必加 -ing），主语 the government 谓语用第三人称单数 increases / expands，末尾 to benefit more elderly people。",
                        "句5–6：注意 joint efforts 和 social groups 均用复数！",
                    ],
                    "refHigh": "With the development of economy and society, notable changes in China's population structure have appeared, making the country enter an aging society gradually. The elderly population in China will continue to increase and the trend of an aging population will become more obvious. In order to meet various challenges brought by the aging population, the country is taking positive measures to enhance its support for care of the elderly citizens. By reforming the social security system, the government continuously increases social security funds and expands its coverage step by step to benefit more elderly people. The government also encourages all kinds of social groups to provide services for the elderly. With the joint efforts of the government and social groups, old people will live a happier life.",
                    "refBasic": "With the development of the economy and society, China's population structure has undergone significant changes, and China is gradually entering an aging society. China's elderly population will continue to grow, and the trend of population aging will become more obvious. To deal with all kinds of challenges brought by population aging, the country is actively taking measures to increase support for elderly care. By reforming the social security system, the government keeps increasing social security funds and gradually expands its coverage so that more elderly people can benefit. The government also encourages various social groups to offer services to the elderly. Under the joint efforts of the government and social groups, elderly people will live a happier life.",
                },
                {
                    "id": "tr_2021_12_3",
                    "badge": "2021年12月 第3套真题",
                    "title": "井冈山：中国革命的红色摇篮",
                    "chinese": "井冈山地处湖南、江西两省交界处，因其辉煌的革命历史被誉为“中国革命的红色摇篮”。1927年10月，毛泽东、朱德等老一辈革命家率领中国工农红军来到这里，开展了艰苦卓绝的斗争，创建了第一个农村革命根据地，点燃了中国革命的星星之火，开辟了“农村包围（besiege）城市，武装夺取政权”这一具有中国特色的革命道路，中国革命从这里迈向胜利。井冈山现有100多处革命旧址，成为一个“没有围墙的革命历史博物馆”，是爱国主义和革命传统教育的重要基地。",
                    "keywords": [
                        {"cn": "井冈山", "en": "Jinggangshan (连写不拆开)"},
                        {"cn": "在……交界处", "en": "located at the junction / on the border of"},
                        {"cn": "中国革命的红色摇篮", "en": "the red cradle of the Chinese revolution"},
                        {"cn": "老一辈革命家", "en": "revolutionaries of the older generation"},
                        {"cn": "中国工农红军", "en": "the Chinese Workers' and Peasants' Red Army"},
                        {"cn": "艰苦卓绝的斗争", "en": "an arduous struggle"},
                        {"cn": "农村革命根据地", "en": "rural revolutionary base area"},
                        {"cn": "点燃星星之火", "en": "ignite the spark of"},
                        {"cn": "武装夺取政权", "en": "seize state power by armed force"},
                        {"cn": "爱国主义教育重要基地", "en": "an important base for patriotism education"},
                    ],
                    "sentenceHints": [
                        "句1：地名 Jinggangshan 连写；“地处……”可处理为过去分词 located at... 作定语，主干为 is known as...。",
                        "句2：时间在 1927 年，全句用一般过去时！以 led 为主谓语，后面四个动词用不定式 to carry out..., create..., ignite..., and open up... 串起；尾句可用强调句 It is right from here that...！",
                        "句3：With over 100 revolutionary sites 作伴随状语（或用 There are...），接 has become... and an important base for...。",
                    ],
                    "refHigh": "Jinggangshan, located at the junction of Hunan Province and Jiangxi Province, is known as \"the red cradle of the Chinese revolution\" because of its glorious revolutionary history. In October 1927, Mao Zedong, Zhu De and other revolutionaries of the older generation led the Chinese Workers' and Peasants' Red Army here to carry out an arduous struggle, create the first rural revolutionary base area, ignite the spark of the Chinese revolution, and open up the revolutionary road with Chinese characteristics of \"besieging the city from the countryside and seizing state power by armed force\". It is right from here that the Chinese revolution marched towards victory. With over 100 revolutionary sites, Jinggangshan has become \"a museum of revolutionary history without walls\" and an important base for patriotism and revolutionary traditional education.",
                    "refBasic": "Jinggangshan, which lies on the border of Hunan and Jiangxi provinces, is praised as \"the red cradle of the Chinese revolution\" for its glorious revolutionary history. In October 1927, Mao Zedong, Zhu De and other revolutionaries of the older generation led the Chinese Workers' and Peasants' Red Army here. They carried out an extremely hard struggle, built the first rural revolutionary base area, lit the spark of the Chinese revolution, and opened up a revolutionary path with Chinese characteristics of \"besieging the cities from the countryside and seizing state power by armed force\". From here, the Chinese revolution marched toward victory. Today there are over 100 revolutionary sites in Jinggangshan, making it \"a museum of revolutionary history without walls\" and an important base for patriotism and revolutionary tradition education.",
                },
            ],
            "highFreqPhrases": [
                {"id": "ph_01", "cat": "文化历史", "cn": "历史悠久", "en": "have / boast a long history"},
                {"id": "ph_02", "cat": "文化历史", "cn": "被誉为……", "en": "be known / hailed / praised as"},
                {"id": "ph_03", "cat": "文化历史", "cn": "沿用至今", "en": "have been maintained to this day"},
                {"id": "ph_04", "cat": "文化历史", "cn": "融合现实与浪漫", "en": "combine realism and romanticism"},
                {"id": "ph_05", "cat": "文化历史", "cn": "四大发明", "en": "the four great inventions"},
                {"id": "ph_06", "cat": "文化历史", "cn": "促进东西方交流", "en": "promote economic and cultural exchanges"},
                {"id": "ph_07", "cat": "文化历史", "cn": "传统美德", "en": "traditional Chinese virtue"},
                {"id": "ph_08", "cat": "文化历史", "cn": "受到海外消费者青睐", "en": "be increasingly favored by overseas consumers"},
                {"id": "ph_09", "cat": "社会民生", "cn": "老龄化社会", "en": "an aging society"},
                {"id": "ph_10", "cat": "社会民生", "cn": "社会保障制度", "en": "the social security system"},
                {"id": "ph_11", "cat": "社会民生", "cn": "在……的共同努力下", "en": "with the joint efforts of"},
                {"id": "ph_12", "cat": "社会民生", "cn": "积极采取措施", "en": "take positive / effective measures"},
                {"id": "ph_13", "cat": "社会民生", "cn": "改善公共设施", "en": "improve public facilities"},
                {"id": "ph_14", "cat": "社会民生", "cn": "扶贫攻坚", "en": "poverty alleviation"},
                {"id": "ph_15", "cat": "社会民生", "cn": "构建和谐社会", "en": "build a harmonious society"},
                {"id": "ph_16", "cat": "社会民生", "cn": "提高生活水平", "en": "improve people's living standards"},
                {"id": "ph_17", "cat": "生态经济", "cn": "可持续发展", "en": "sustainable development"},
                {"id": "ph_18", "cat": "生态经济", "cn": "减少碳排放", "en": "reduce carbon emissions"},
                {"id": "ph_19", "cat": "生态经济", "cn": "生态保护措施", "en": "ecological protection measures"},
                {"id": "ph_20", "cat": "生态经济", "cn": "脆弱的生态系统", "en": "fragile ecosystems"},
                {"id": "ph_21", "cat": "生态经济", "cn": "对外开放门户", "en": "a crucial gateway for opening-up"},
                {"id": "ph_22", "cat": "生态经济", "cn": "国际化营商环境", "en": "an international business environment"},
                {"id": "ph_23", "cat": "生态经济", "cn": "最受欢迎的旅游目的地之一", "en": "one of the most popular tourist destinations"},
                {"id": "ph_24", "cat": "生态经济", "cn": "平均海拔", "en": "with an average altitude of"},
                {"id": "ph_25", "cat": "教育科技", "cn": "培养自主学习能力", "en": "cultivate independent learning ability"},
                {"id": "ph_26", "cat": "教育科技", "cn": "培养批判性思维", "en": "cultivate critical thinking skills"},
                {"id": "ph_27", "cat": "教育科技", "cn": "拓宽国际视野", "en": "broaden one's global perspective"},
                {"id": "ph_28", "cat": "教育科技", "cn": "从竞争者中脱颖而出", "en": "stand out from competitors"},
                {"id": "ph_29", "cat": "教育科技", "cn": "辨别真假新闻", "en": "tell real news stories from fake ones"},
                {"id": "ph_30", "cat": "教育科技", "cn": "人工智能引发岗位替代担忧", "en": "raise concerns about job displacement"},
                {"id": "ph_31", "cat": "写作高频", "cn": "对……产生深远影响", "en": "exert a profound influence on"},
                {"id": "ph_32", "cat": "写作高频", "cn": "起着至关重要的作用", "en": "play a vital / pivotal role in"},
                {"id": "ph_33", "cat": "写作高频", "cn": "高度重视……", "en": "attach great importance to"},
                {"id": "ph_34", "cat": "写作高频", "cn": "把知识付诸实践", "en": "put knowledge into practice"},
                {"id": "ph_35", "cat": "写作高频", "cn": "应对各种挑战", "en": "cope with various challenges"},
                {"id": "ph_36", "cat": "写作高频", "cn": "无可争辩的是……", "en": "it is beyond dispute that"},
            ],
        },
        "listening": {
            "listeningMap": "/assets/guides/listening_map-116.png",
            "guessMantra": [
                {"rule": "两义相近都不选，两义相反选其一", "tip": "选项里有两个意思几乎一样时通常都是陪跑干扰项；一对正反义选项往往藏着唯一真答案。"},
                {"rule": "重复词语或正确，包含关系就选大", "tip": "三个选项反复共同指向的核心话题词往往锁定答案范围；范围宽泛概括的选项比过于绝对狭隘的更稳。"},
                {"rule": "主旨题多选抽象，违背常识则排除", "tip": "问主旨/结论时优先选抽象概括项；与公认科学/生活常识相悖的选项果断划掉。"},
                {"rule": "视听一致 + 同义改写（必杀铁律）", "tip": "只有 1 个选项被读到直接选它；2–3 个被读到时警惕“删减/编造/张冠李戴”，盯紧原文同义改写与问题本身！"},
            ],
            "phoneticsDrills": [
                {
                    "title": "英美发音五大核心区别（考试男女英美混搭）",
                    "items": [
                        {"label": "元音 + r（美音卷舌 / 英音不卷）", "samples": ["far", "car", "door", "of course"]},
                        {"label": "英音 [ɔː]/[ɒ] → 美音 [ɑː]", "samples": ["water", "coffee", "daughter", "bought", "law"]},
                        {"label": "英音 [ɑː] → 美音 [æ]", "samples": ["half", "last", "bath", "answer"]},
                        {"label": "非重读词中字母 t 浊化弹舌音", "samples": ["city", "forty", "butter", "matter", "better"]},
                    ],
                },
                {
                    "title": "四大连读与缩读现象（听懂吞音的关键）",
                    "items": [
                        {"label": "① 失爆（爆破音只做口型不送气）", "samples": ["sit down", "a hot day", "a good teacher", "could be"]},
                        {"label": "② 击穿（辅音 + h 开头，h 不发音）", "samples": ["like her", "in his car", "ask him", "tell her"]},
                        {"label": "③ 辅音 + 元音连读（高频必听）", "samples": ["not at all", "look into", "for instance", "put it off", "take it easy"]},
                        {"label": "④ 辅音连读音变（[t]+[j]=[tʃ], [d]+[j]=[dʒ]）", "samples": ["Why don't you come here?", "Nice to meet you.", "Would you please?", "How did you get there?"]},
                    ],
                },
            ],
            "typeStrategies": [
                {
                    "type": "Section A · 长对话",
                    "quota": "2 篇 · 8 题 · 占 8% (56分)",
                    "target": "难度最低，力争全对（最多错 1 题）",
                    "steps": [
                        "男女对话、英美混搭，注意语调/态度变化（警惕正话反说）。",
                        "听前快速勾画选项名词（名 > 动/形），尽量少画词减轻记忆负担。",
                        "重点抓前三句（正式访谈定主题）、疑问句后的回答、总结词后的核心观点，严格遵守题文同序。",
                    ],
                },
                {
                    "type": "Section B · 听力篇章",
                    "quota": "2 篇 · 7 题 · 占 7% (49分)",
                    "target": "难度适中，稳拿 5–6 题",
                    "steps": [
                        "三大高频题材：医疗健康（总分结构，抓专家观点）、科学研究（抓学术概念/数字/研究结论）、人物传记（抓转折/结局/感想）。",
                        "听中边排错边选择，锁定「视听一致 + 同义改写」选项。",
                    ],
                },
                {
                    "type": "Section C · 讲话/报道/讲座",
                    "quota": "3 篇 · 10 题 · 占 20% (142分)",
                    "target": "每题 14.2 分得分王！死磕这一块",
                    "steps": [
                        "基本为总-分、分-总或总-分-总结构；开篇首句、结尾总结句必出题。",
                        "竖看 4 个选项找差异点，听中耳朵紧盯信号词（转折 but/however、因果 therefore、强调 crucially/in fact、最高级/数字）。",
                    ],
                },
            ],
            "signalWords": [
                {"group": "转折对比（最高频出题点）", "words": ["but", "however", "yet", "in fact", "actually", "instead", "on the contrary", "nevertheless"]},
                {"group": "因果与结论（抓观点必听）", "words": ["therefore", "as a result", "consequently", "this means that", "so", "in conclusion", "all in all", "in other words"]},
                {"group": "强调与聚焦（答案就在后面）", "words": ["crucially", "especially", "in particular", "particularly", "above all", "indeed", "obviously", "essentially"]},
                {"group": "研究与专家观点", "words": ["according to", "research suggests", "the study found", "researchers conceded", "one positive consequence", "the problem lies in"]},
                {"group": "举例与序数", "words": ["for example", "for instance", "such as", "firstly", "the first", "the smallest-ever", "most importantly"]},
            ],
            "drills": [
                {
                    "id": "ls_2024_06_conv1",
                    "section": "Section A · 长对话",
                    "badge": "2024年6月 第1套 · Conversation 1",
                    "title": "新买的搅拌机与自制健康果汁（4 题）",
                    "voicesNote": "男女英美混搭：男声 US Andrew · 女声 UK Sonia",
                    "script": [
                        {"speaker": "M", "voice": "en-US-AndrewNeural", "en": "I've just bought a new blender.", "cn": "男：我刚买了一台新搅拌机。"},
                        {"speaker": "W", "voice": "en-GB-SoniaNeural", "en": "What's that?", "cn": "女：那是什么？"},
                        {"speaker": "M", "voice": "en-US-AndrewNeural", "en": "A blender, you know, a machine that blends food.", "cn": "男：搅拌机，你知道的，一台搅拌食物的机器。"},
                        {"speaker": "W", "voice": "en-GB-SoniaNeural", "en": "Ah, yes, of course. The electric kitchen appliance.", "cn": "女：啊，是的，当然，那种厨房电器。"},
                        {"speaker": "M", "voice": "en-US-AndrewNeural", "en": "Exactly. This one is state of the art. I've been meaning to buy one for a while, and I did thorough research on which specific model to get. I read through maybe hundreds of online user reviews. Anyway, it's amazing.", "cn": "男：没错，这台是最先进的。我一直想买一台，对买哪个具体型号做了充分研究，大概读了数百条在线用户评论。总之太棒了。", "qRef": 1},
                        {"speaker": "W", "voice": "en-GB-SoniaNeural", "en": "Really? What could be so special about it? I mean, it's just a blender.", "cn": "女：真的吗？有什么特别的？它不就是台搅拌机嘛。"},
                        {"speaker": "M", "voice": "en-US-AndrewNeural", "en": "Well, basically, it's just a very good one. It feels heavy and sturdy and well-made. It also has lots of power and can easily cut and crush practically anything. This way, the soups and juices I make come out really fine and smooth, with no lumpy bits.", "cn": "男：它又重又结实做工精良，马力很大几乎什么都能粉碎，做出的汤和果汁非常细腻顺滑，没有结块。"},
                        {"speaker": "W", "voice": "en-GB-SoniaNeural", "en": "Hmm, I see. I've never thought of getting one myself. It sounds like the kind of thing that, for me personally, I would rarely use.", "cn": "女：嗯，我明白了。我从来没想过自己买一台，感觉对我来说买了也很少用。", "qRef": 2},
                        {"speaker": "M", "voice": "en-US-AndrewNeural", "en": "I've never had one before, and now that I do, I use it all the time. I'll make a fresh fruit juice in the morning, maybe not every morning, but three or four times a week, and it feels fantastic. It's a really healthy habit.", "cn": "男：我以前也没买过，现在有了几乎天天用。我早上会打一杯新鲜果汁，一周三四次，感觉棒极了，真是非常健康的习惯。", "qRef": 3},
                        {"speaker": "W", "voice": "en-GB-SoniaNeural", "en": "I can imagine that must feel quite satisfying. I can picture you getting all creative in the kitchen, and trying out a multitude of different ingredients. And it's obviously going to be healthier than buying packaged juice from a supermarket.", "cn": "女：我能想象那很有满足感，你在厨房发挥创意尝试各种食材，而且显然比超市买的包装果汁健康多了。"},
                        {"speaker": "M", "voice": "en-US-AndrewNeural", "en": "It's so much healthier. It's not even close. Did you know that store-bought juice is like 10 percent sugar?", "cn": "男：健康太多了，根本没法比。你知道商店买的果汁含糖量高达 10% 吗？", "qRef": 4},
                        {"speaker": "W", "voice": "en-GB-SoniaNeural", "en": "Right. So then, you bought it for the health benefits?", "cn": "女：对。所以你是为了健康益处才买的？"},
                        {"speaker": "M", "voice": "en-US-AndrewNeural", "en": "Mostly yes. Basically, it allows me to have a more varied diet with a far wider assortment of nutrients. Because it's not only fruit in my morning juices, you see. I can also throw in vegetables, nuts, yogurts, cereals, anything that tickles my fancy.", "cn": "男：主要是的。它让我饮食更多样，摄入更丰富的营养成分，除了水果还能加蔬菜、坚果、酸奶、谷物，任何我喜欢的都行。"},
                    ],
                    "questions": [
                        {
                            "num": 1,
                            "q": "What does the man say he did before buying the blender?",
                            "options": [
                                "Read numerous comments users put online.",
                                "Blended all his food without using a machine.",
                                "Searched for the state-of-the-art models of blenders.",
                                "Did thorough research on the price of kitchen appliances.",
                            ],
                            "answer": 0,
                            "explain": "原文男士明确提到：I read through maybe hundreds of online user reviews（阅读了数百条在线用户评论），同义替换为 Read numerous comments users put online。干扰项 D 偷换为“价格研究”，原文是“研究具体型号”。",
                        },
                        {
                            "num": 2,
                            "q": "What does the woman say she has never thought of doing?",
                            "options": [
                                "Eating any blended food.",
                                "Buying a blender herself.",
                                "Using machines to do her cooking.",
                                "Making soups and juices for herself.",
                            ],
                            "answer": 1,
                            "explain": "原文女士原话：I've never thought of getting one myself（我从来没想过自己买一台），直接对应 B 项 Buying a blender herself。",
                        },
                        {
                            "num": 3,
                            "q": "What does the man say is a really healthy habit?",
                            "options": [
                                "Cooking every meal creatively in the kitchen.",
                                "Paying due attention to his personal hygiene.",
                                "Eating breakfast punctually every morning.",
                                "Making his own fresh fruit juice regularly.",
                            ],
                            "answer": 3,
                            "explain": "原文男士说每周三四次早上自制新鲜果汁（make a fresh fruit juice... three or four times a week），并紧接着评价 It's a really healthy habit，同义改写为 Making his own fresh fruit juice regularly。",
                        },
                        {
                            "num": 4,
                            "q": "What do we learn about store-bought juice from the conversation?",
                            "options": [
                                "One-tenth of it is sugar.",
                                "It looks healthy and attractive.",
                                "One's fancy may be tickled by it.",
                                "It contains an assortment of nutrients.",
                            ],
                            "answer": 0,
                            "explain": "原文男士问：Did you know that store-bought juice is like 10 percent sugar? 10% 同义改写为 One-tenth（十分之一）！C/D 项是男士自制果汁的特点，属于典型张冠李戴干扰。",
                        },
                    ],
                },
                {
                    "id": "ls_2024_06_conv2",
                    "section": "Section A · 长对话",
                    "badge": "2024年6月 第1套 · Conversation 2",
                    "title": "访谈：伯克顿村庄的华丽蜕变（4 题）",
                    "voicesNote": "男女英美混搭：女主持 US Aria · 男村长 UK Ryan",
                    "script": [
                        {"speaker": "W", "voice": "en-US-AriaNeural", "en": "Today, we have a very interesting guest. Mr. Thomas Benjamin Grimm, the mayor of Berkton, is here to talk about his job and responsibilities, overseeing this charming village. Mr. Grimm, thank you for being here.", "cn": "女：今天我们请到了伯克顿村长格里姆先生来谈谈管理这座迷人村庄的工作。欢迎您。"},
                        {"speaker": "M", "voice": "en-GB-RyanNeural", "en": "Thank you for having me.", "cn": "男：谢谢邀请。"},
                        {"speaker": "W", "voice": "en-US-AriaNeural", "en": "I'd like to start by stating the obvious. Berkton has become one of the most popular tourist destinations in the country, and this has happened under your watch. Just how did you achieve this?", "cn": "女：伯克顿在您的任内已成为全国最受欢迎的旅游胜地之一，您是如何做到的？", "qRef": 5},
                        {"speaker": "M", "voice": "en-GB-RyanNeural", "en": "The achievement belongs to all the residents of Berkton. It was a shared effort, where everybody pitched in for the communal good.", "cn": "男：成就属于伯克顿全体居民，是大家为了共同利益齐心协力的结果。"},
                        {"speaker": "W", "voice": "en-US-AriaNeural", "en": "But how did this change happen? In about 10 years, Berkton has gone from a relatively unheard-of sleepy village to a must-see destination.", "cn": "女：这种变化是怎么发生的？大约十年间，伯克顿从一个相对闻所未闻的寂静小村变成了必游之地。", "qRef": 6},
                        {"speaker": "M", "voice": "en-GB-RyanNeural", "en": "Yes, the change has truly been remarkable. Berkton was always fortunate to be endowed with such a beautiful natural allure. The Embry Hills above the village remain untouched by human development, and the Sonora Valley just below it is equally stunning.", "cn": "男：是的，变化非常显著。伯克顿一向得天独厚，拥有迷人的自然风貌。"},
                        {"speaker": "M", "voice": "en-GB-RyanNeural", "en": "The transformation commenced in a town hall meeting in spring 2008, over 10 years ago now, when an overwhelming majority of neighbors voted in favor of Motion 836. This legislative proposal essentially set out to harmonize the aesthetic appearance of all the houses in Berkton. The idea was that if all the properties looked a certain way with shared design features, then a village as a whole would look more beautiful. And it worked.", "cn": "男：转变始于 2008 年春季市政厅会议，绝大多数居民投票赞成 836 号动议——核心目标是统一协调伯克顿所有房屋的美学外观，结果真的奏效了。", "qRef": 7},
                        {"speaker": "W", "voice": "en-US-AriaNeural", "en": "It certainly did. I'm looking now at a before-and-after photo, and the change is truly remarkable. It's hard to believe it's the same place. And how do the neighbors feel now?", "cn": "女：确实如此，我正看着前后对比照，简直不敢相信是同一个地方。邻居们现在感觉如何？"},
                        {"speaker": "M", "voice": "en-GB-RyanNeural", "en": "Great pride, I would say.", "cn": "男：非常自豪。"},
                        {"speaker": "W", "voice": "en-US-AriaNeural", "en": "But what about the multitudes of visitors now crowding the streets? Is everyone happy about that?", "cn": "女：但现在挤满街道的大批游客呢，大家对此高兴吗？"},
                        {"speaker": "M", "voice": "en-GB-RyanNeural", "en": "The tourists we receive are a blessing, as they have completely revitalized our local economy. Every visitor is warmly welcome.", "cn": "男：游客是一种福气，因为他们彻底振兴了我们的当地经济，我们热烈欢迎每一位游客。", "qRef": 8},
                    ],
                    "questions": [
                        {
                            "num": 5,
                            "q": "What is the question the woman asked Mr. Grimm after the introduction?",
                            "options": [
                                "How he has made himself popular as the mayor of Berkton.",
                                "How the residents will turn Berkton into a tourist attraction.",
                                "How charming he himself considers the village of Berkton to be.",
                                "How he has led people of Berkton to change the village radically.",
                            ],
                            "answer": 3,
                            "explain": "正式访谈前三句定出题点！女士问伯克顿在你任内变成全国最受欢迎旅游地，“Just how did you achieve this?” 对应 D 项“如何带领居民彻底改变了村庄”。注意 B 项时态 will（将要）错误。",
                        },
                        {
                            "num": 6,
                            "q": "What do we learn about Berkton 10 years ago?",
                            "options": [
                                "It was developed only to a limited extent.",
                                "It was totally isolated as a sleepy village.",
                                "It was relatively unknown to the outside.",
                                "It was endowed with rare natural resources.",
                            ],
                            "answer": 2,
                            "explain": "女士提到 a relatively unheard-of sleepy village，其中 relatively unheard-of 精准同义替换为 relatively unknown！B 项 totally isolated 过于绝对，果断排除。",
                        },
                        {
                            "num": 7,
                            "q": "What resulted from the passing of the legislative proposal Motion 836?",
                            "options": [
                                "All the properties in Berkton were designed by the same architect.",
                                "The majority of residents lived in harmony with their neighbors.",
                                "The majority of residents enjoyed cosy housing conditions.",
                                "All the houses in Berkton looked aesthetically similar.",
                            ],
                            "answer": 3,
                            "explain": "原文：harmonize the aesthetic appearance of all the houses... with shared design features，直接对应 D 项 looked aesthetically similar。",
                        },
                        {
                            "num": 8,
                            "q": "Why does the man say the tourists are a blessing to Berkton?",
                            "options": [
                                "They have helped boost the local economy.",
                                "They have made the residents unusually proud.",
                                "They have contributed considerably to its popularity.",
                                "They have brought happiness to everyone in the village.",
                            ],
                            "answer": 0,
                            "explain": "因果信号词 as 后面直接出答案：as they have completely revitalized our local economy（振兴当地经济 → boost the local economy）。",
                        },
                    ],
                },
                {
                    "id": "ls_2024_06_pass1",
                    "section": "Section B · 听力篇章",
                    "badge": "2024年6月 第1套 · Passage 1",
                    "title": "科学研究：世界最小遥控步行微型机器人（3 题）",
                    "voicesNote": "美音男声播报 · US AndrewNeural",
                    "script": [
                        {"speaker": "P", "voice": "en-US-AndrewNeural", "en": "Researchers in the U.S. have created a remote-controlled robot that is so small it can walk on the top of a U.S. penny.", "cn": "美国研究人员发明了一种极小的遥控机器人，小到可以在一美分硬币表面行走。"},
                        {"speaker": "P", "voice": "en-US-AndrewNeural", "en": "In research published in the journal Science Robotics, a team at Northwestern University said the crab-like robot is 0.5 millimeters wide. Researchers described it as the smallest-ever remote-controlled walking robot.", "cn": "西北大学团队在《科学·机器人学》发表研究称，这款螃蟹状机器人宽仅 0.5 毫米，是有史以来最小的遥控步行机器人。", "qRef": 9},
                        {"speaker": "P", "voice": "en-US-AndrewNeural", "en": "The tiny robot can bend, twist, crawl, walk, turn, and even jump without the use of complex hardware or special power. The engineers said this is because the robot is powered by the elastic property of its body.", "cn": "该微型机器人无需复杂硬件或特殊动力就能弯曲、扭动、爬行、行走、转弯甚至跳跃，因为它是靠自身躯体的弹性驱动的。", "qRef": 10},
                        {"speaker": "P", "voice": "en-US-AndrewNeural", "en": "To construct the robot, the researchers used a shape-memory alloy material that transforms to its remembered shape when heated. Using a laser, the team is able to heat the robot at specific parts of its body, causing it to change shape. As the robot deforms and goes back to its original shape, it creates movement from one place to another.", "cn": "团队采用形状记忆合金材料，用激光加热特定部位使其变形并在冷却后复原，从而产生位移。"},
                        {"speaker": "P", "voice": "en-US-AndrewNeural", "en": "\"Because these structures are so tiny, the rate of cooling is very fast,\" project lead Professor John A. Rogers said. \"In fact, reducing the sizes of these robots allows them to run faster.\"", "cn": "负责人罗杰斯教授说：“因为结构极小，冷却极快，缩小尺寸反而让它们跑得更快。”"},
                        {"speaker": "P", "voice": "en-US-AndrewNeural", "en": "While the research is still in the exploratory phase, the team believes that technology could lead to micro-sized robots that can perform practical tasks in tightly confined spaces.", "cn": "尽管研究仍处探索阶段，团队相信该技术将催生能在极其狭小空间执行实用任务的微型机器人。", "qRef": 11},
                        {"speaker": "P", "voice": "en-US-AndrewNeural", "en": "\"You might imagine micro-robots as agents to repair or assemble small structures or machines in industry, or as surgical assistants to clear clogged arteries, to stop internal bleeding, or to eliminate cancerous tumors—all in minimally invasive procedures,\" Rogers said.", "cn": "“你可以想象微型机器人在工业中修复微结构，或在微创手术中疏通动脉、止血或清除肿瘤。”"},
                    ],
                    "questions": [
                        {
                            "num": 9,
                            "q": "What does the passage say about a team of researchers at Northwestern University?",
                            "options": [
                                "They have created the smallest remote-controlled walking robot in the world.",
                                "They are going to publish their research findings in the journal Science Robotics.",
                                "They are the first to build a robot that can bend, crawl, walk, turn and even jump.",
                                "They are engaged in research on a remote-controlled robot which uses special power.",
                            ],
                            "answer": 0,
                            "explain": "最高级信号词 smallest-ever 直接定位！原文：the smallest-ever remote-controlled walking robot → 视听一致秒选 A。B 项把已发表（published）偷换为将发表（are going to）。",
                        },
                        {
                            "num": 10,
                            "q": "What did the researchers say about the robot they created?",
                            "options": [
                                "It changes its shape by complex hardware.",
                                "It is operated by a special type of tiny motor.",
                                "It moves from one place to another by memory.",
                                "It is powered by the elastic property of its body.",
                            ],
                            "answer": 3,
                            "explain": "因果信号词 because 后原词复现：powered by the elastic property of its body，精准锁定 D！A 项与原文 without complex hardware 完全相反。",
                        },
                        {
                            "num": 11,
                            "q": "What do the researchers expect their robots to do in the future?",
                            "options": [
                                "Replace humans in exploratory tasks.",
                                "Perform tasks in tightly confined spaces.",
                                "Explore the structure of clogged arteries.",
                                "Assist surgeons in highly complex surgery.",
                            ],
                            "answer": 1,
                            "explain": "尾段团队展望：perform practical tasks in tightly confined spaces，视听一致直接选 B！",
                        },
                    ],
                },
                {
                    "id": "ls_2024_06_pass2",
                    "section": "Section B · 听力篇章",
                    "badge": "2024年6月 第1套 · Passage 2",
                    "title": "趣闻科普：“精英睡眠者”的基因秘密（4 题）",
                    "voicesNote": "英音女声播报 · UK SoniaNeural",
                    "script": [
                        {"speaker": "P", "voice": "en-GB-SoniaNeural", "en": "I don't want to boast or anything, but I have always considered myself something of an elite sleeper. Given the opportunity, I will sleep for marathon stretches and can doze through the most extreme situations.", "cn": "我并非吹嘘，但我一向自认是个“精英睡眠者”，一有机会就能超长酣睡。"},
                        {"speaker": "P", "voice": "en-GB-SoniaNeural", "en": "On one very rough ferry crossing on the route to the Isles of Scilly, for example, my traveling companion spent the entire three-hour ride throwing up in the bathroom while I dozed happily on a plastic chair.", "cn": "例如在前往锡利群岛的一艘颠簸渡轮上，我的旅伴整整三小时都在洗手间呕吐，而我却在塑料椅上愉快地打盹。", "qRef": 12},
                        {"speaker": "P", "voice": "en-GB-SoniaNeural", "en": "Unfortunately, it has come to my attention that I am not an elite sleeper after all. It seems I am just lazy, because elite sleepers are defined as the approximately 3 percent of the population who are biologically programmed to need less sleep than the rest of us.", "cn": "可惜后来我发现自己根本不是精英睡眠者而只是懒——因为精英睡眠者指的是约占人口 3%、天生生理上就需要更少睡眠的人。", "qRef": 13},
                        {"speaker": "P", "voice": "en-GB-SoniaNeural", "en": "According to a study that came out in March, elite sleepers have rare genetic changes, which means they can sleep fewer hours than mere mortals without any risk of cognitive decline.", "cn": "一项三月发表的研究表明，精英睡眠者拥有罕见基因变异，睡得少也不会出现认知衰退风险。"},
                        {"speaker": "P", "voice": "en-GB-SoniaNeural", "en": "It may not be possible to change your own genes, but can you train yourself to need less sleep? Is there a non-biological way to reach elite sleeper status? I have spent the past year trying to answer that question. Not for fun, I should add, but because having a baby has severely disrupted my sleep, for which I still have a great passion.", "cn": "改变基因或许不可能，但你能训练自己少睡吗？过去一年我一直在试图回答这个问题，因为生了宝宝严重打乱了我热爱的睡眠。", "qRef": 14},
                        {"speaker": "P", "voice": "en-GB-SoniaNeural", "en": "For a while, I assumed I'd be forced to become one of those people who jumps out of bed at the crack of dawn. After a year of tough scientific study, however, I have discovered being forced to get up early in the morning is very different from being an early bird.", "cn": "有段时间我以为自己会被迫变成黎明即起的人；然而经过一年艰苦研究，我发现被迫早起和天生早起者截然不同。", "qRef": 15},
                    ],
                    "questions": [
                        {
                            "num": 12,
                            "q": "What does the speaker say she did on her ride to the Isles of Scilly?",
                            "options": [
                                "She threw up in the bathroom.",
                                "She slept during the entire ride.",
                                "She dozed off for a few minutes.",
                                "She boasted of her marathon race.",
                            ],
                            "answer": 1,
                            "explain": "注意人物区分！在卫生间呕吐的是旅伴（my traveling companion），说话者自己在整个三小时航程里都在椅子上睡觉，选 B。",
                        },
                        {
                            "num": 13,
                            "q": "What do we learn from the passage about elite sleepers?",
                            "options": [
                                "They are mostly immune to cognitive impairment.",
                                "They can sleep soundly during a rough ride at sea.",
                                "They are genetically determined to need less sleep.",
                                "They constitute about 13 percent of the population.",
                            ],
                            "answer": 2,
                            "explain": "原文 biologically programmed to need less sleep + rare genetic changes 同义改写为 genetically determined to need less sleep（C）。注意 D 项经典数字陷阱：原文是 3% 不是 13%！",
                        },
                        {
                            "num": 14,
                            "q": "What has the speaker been trying to find out over the past year?",
                            "options": [
                                "Whether there is a way to reach elite status.",
                                "Whether it is possible to modify one's genes.",
                                "Whether having a baby impacts one's passion.",
                                "Whether one can train themselves to sleep less.",
                            ],
                            "answer": 3,
                            "explain": "疑问句处直接出题！can you train yourself to need less sleep? I have spent the past year trying to answer that question → 选 D。",
                        },
                        {
                            "num": 15,
                            "q": "What has the speaker discovered after a year of tough scientific study?",
                            "options": [
                                "It is in fact quite possible to nurture a passion for sleep.",
                                "Babies can severely disrupt their parents' sleep patterns.",
                                "Being forced to rise early differs from being an early bird.",
                                "New parents are forced to jump out of bed at the crack of dawn.",
                            ],
                            "answer": 2,
                            "explain": "尾句转折词 however 必出题！being forced to get up early... is very different from being an early bird → 同义改写为 C（differs from）。",
                        },
                    ],
                },
                {
                    "id": "ls_2024_06_rec1",
                    "section": "Section C · 讲话/报道/讲座 (20% 得分王)",
                    "badge": "2024年6月 第1套 · Recording 1",
                    "title": "心理学讲座：你会察觉自己的看法被悄悄改变了吗？（3 题）",
                    "voicesNote": "美音女声学术讲座 · US AriaNeural",
                    "script": [
                        {"speaker": "L", "voice": "en-US-AriaNeural", "en": "If you read an article about a controversial issue, do you think you'd realize if it had changed your beliefs? No one knows your own mind like you do. It seems obvious that you would know if your beliefs had shifted.", "cn": "如果你读了一篇争议话题文章，你觉得自己会察觉看法被改变了吗？似乎显而易见你会知道。"},
                        {"speaker": "L", "voice": "en-US-AriaNeural", "en": "And yet, a new paper in The Quarterly Journal of Experimental Psychology suggests that we actually have very poor awareness of our own belief change, meaning that we will tend to underestimate how much we've been swayed by a convincing article.", "cn": "然而，《实验心理学季刊》一篇新论文指出，我们对自己信念变化其实知之甚少，往往会低估一篇有说服力的文章对我们的影响。", "qRef": 16},
                        {"speaker": "L", "voice": "en-US-AriaNeural", "en": "The researchers recruited over 200 undergraduates across two studies and focused on their beliefs about whether physical punishment of kids is an effective form of discipline. The students reported their initial beliefs on a scale from 1 to 9.", "cn": "研究人员招募了 200 多名本科生，调查他们对体罚孩子是否有效的初始态度（1 至 9 分）。"},
                        {"speaker": "L", "voice": "en-US-AriaNeural", "en": "Several weeks later, they were given one of two research-based texts arguing either in favor of physical punishment or against it. After reading, they scored their beliefs again and were asked to recall their initial belief at the start of the study.", "cn": "几周后他们阅读支持或反对体罚的研究文章，随后再次评分，并回忆最初的立场。"},
                        {"speaker": "L", "voice": "en-US-AriaNeural", "en": "The students' belief about physical punishment changed when they read a text that argued against their own initial position. Crucially, the memory of their initial belief was shifted in the direction of their new belief.", "cn": "当读到与初始立场相反的文章时，学生对体罚的看法改变了；关键在于，他们对最初立场的记忆也向新看法偏移了。", "qRef": 17},
                        {"speaker": "L", "voice": "en-US-AriaNeural", "en": "The more their belief had changed, the larger this memory bias tended to be, suggesting the students were relying on their current belief to deduce their initial belief.", "cn": "看法改变越大，记忆偏差越严重，说明学生在用当下看法倒推自己原本的看法。"},
                        {"speaker": "L", "voice": "en-US-AriaNeural", "en": "The researchers conceded that this research was about changes to mostly moderate beliefs. It's likely the findings would be different in the context of changes to extreme or deeply held beliefs.", "cn": "研究人员承认，该研究主要针对温和看法；如果是极端或根深蒂固的信念，结果可能不同。", "qRef": 18},
                        {"speaker": "L", "voice": "en-US-AriaNeural", "en": "However, our beliefs on most topics are in the moderate range, and these intriguing findings suggest we are mostly ignorant of how what we just read has updated and altered our own position.", "cn": "然而我们对大多数话题的态度都在温和区间，我们大多察觉不到刚读到的内容如何改写了我们的立场。"},
                    ],
                    "questions": [
                        {
                            "num": 16,
                            "q": "What does a new paper in The Quarterly Journal of Experimental Psychology suggest?",
                            "options": [
                                "We have poor awareness of how many controversial issues are being debated.",
                                "No one knows better than yourself what you are thinking about at the moment.",
                                "No one can change your opinions more than those who speak in a convincing tone.",
                                "We are likely to underestimate how much we can be swayed by a convincing article.",
                            ],
                            "answer": 3,
                            "explain": "开篇转折词 And yet 后直出新论文结论：tend to underestimate how much we've been swayed by a convincing article → 完美视听一致选 D！每题 14.2 分稳稳入袋。",
                        },
                        {
                            "num": 17,
                            "q": "What happened when the students read a text that argued against their own initial position?",
                            "options": [
                                "Their belief about physical punishment changed.",
                                "Their memory pushed them toward a current belief.",
                                "The memory of their initial belief came back to them.",
                                "Their experiences of physical punishment haunted them.",
                            ],
                            "answer": 0,
                            "explain": "原文原句复现：The students' belief about physical punishment changed when they read a text that argued against their own initial position → 选 A。B 项因果倒置（是新看法拉偏了记忆）。",
                        },
                        {
                            "num": 18,
                            "q": "What did the researchers concede concerning their findings?",
                            "options": [
                                "They apparently have little to do with moderate beliefs.",
                                "They don't reflect the changes of view on physical punishment.",
                                "They may not apply to changes to extreme or deeply held beliefs.",
                                "They are unlikely to alter people's position without more evidence.",
                            ],
                            "answer": 2,
                            "explain": "动词 conceded 精准定位尾段！the findings would be different in the context of changes to extreme or deeply held beliefs → 同义改写为 C（may not apply to）。",
                        },
                    ],
                },
                {
                    "id": "ls_2024_06_rec2",
                    "section": "Section C · 讲话/报道/讲座 (20% 得分王)",
                    "badge": "2024年6月 第1套 · Recording 2",
                    "title": "社会观察：美国母亲比例下降与大龄生育趋势（3 题）",
                    "voicesNote": "英音男声播报 · UK RyanNeural",
                    "script": [
                        {"speaker": "L", "voice": "en-GB-RyanNeural", "en": "As the American population grows, so does the number of American moms. But more than a century after Mother's Day became an official holiday, the share of the American population who are mothers is at the lowest point in a quarter century.", "cn": "尽管美国总人口和母亲绝对人数在增长，但母亲在总人口中所占比例却跌至 25 年来的最低点。"},
                        {"speaker": "L", "voice": "en-GB-RyanNeural", "en": "It's frequently noted that fertility rates are falling sharply in richer countries. But the less observed consequence of this trend is that a decline in births can also mean a decline in motherhood in general. According to my analysis of data from the Census Bureau, the decline of American motherhood is real, occurring very quickly, and may continue for some time yet.", "cn": "人们常注意到富裕国家生育率骤降，而据我对人口普查局数据的分析，美国母亲群体比例的下降真实存在、发生极快且将持续。", "qRef": 19},
                        {"speaker": "L", "voice": "en-GB-RyanNeural", "en": "Not only are moms making up less of the population, but their characteristics are changing too. In just the past few years, the peak childbearing age range for American women has advanced from 25 to 29 to 30 to 34.", "cn": "母亲不仅占比减少，特征也在变化：近几年美国女性生育高峰年龄从 25–29 岁推迟到了 30–34 岁。"},
                        {"speaker": "L", "voice": "en-GB-RyanNeural", "en": "One positive consequence of this age shift is that a larger proportion of new mothers are economically prepared to raise children. Less positively, however, having children later in life can increase the risk of health complications.", "cn": "这一年龄推迟的积极后果是，更高比例的新手妈妈在经济上已做好抚养孩子的准备；但消极面是晚育会增加健康并发症风险。", "qRef": 20},
                        {"speaker": "L", "voice": "en-GB-RyanNeural", "en": "Even as motherhood rates decline, Mother's Day will endure. In fact, retail spending on the holiday appears to be rising. But one factor might be that the proportion of women who are the mothers of adult children is rising, and those adult children may spend more generously when it comes to celebrating the moms they no longer live with.", "cn": "尽管母亲比例下降，母亲节零售消费却在上升；原因之一可能是拥有成年子女的母亲比例升高，成年子女在为不再同住的妈妈庆祝时花钱更慷慨。", "qRef": 21},
                    ],
                    "questions": [
                        {
                            "num": 19,
                            "q": "What does the speaker conclude from her analysis of the Census Bureau's data?",
                            "options": [
                                "American moms have been increasingly inclined to live alone.",
                                "The American population has been on the rise in the past 25 years.",
                                "American motherhood has actually been on the decline.",
                                "The fertility rates in America have in fact been falling sharply.",
                            ],
                            "answer": 2,
                            "explain": "定位词 Census Bureau 后原话：the decline of American motherhood is real → 选 C！D 项偷换概念（原文说的是 richer countries 富裕国家生育率下降，并非特指美国）。",
                        },
                        {
                            "num": 20,
                            "q": "What does the speaker say is a positive consequence of the age shift in childbearing?",
                            "options": [
                                "More new mothers tend to take greater care of their children.",
                                "More new mothers are economically able to raise children.",
                                "A larger proportion of women take pride in their children.",
                                "A larger proportion of women really enjoy motherhood.",
                            ],
                            "answer": 1,
                            "explain": "信号短语 One positive consequence 后直接给出：a larger proportion of new mothers are economically prepared to raise children → 同义改写为 B（economically able）。",
                        },
                        {
                            "num": 21,
                            "q": "What might be one explanation for the rise in retail spending on Mother's Day?",
                            "options": [
                                "The meaning of motherhood has changed considerably.",
                                "More and more mothers go shopping to treat themselves.",
                                "More mothers have adult children celebrating the holiday.",
                                "The number of American mothers has been growing steadily.",
                            ],
                            "answer": 2,
                            "explain": "尾句转折词 But one factor might be 后精准出题：拥有成年子女的母亲比例上升，且成年子女更舍得花钱庆祝母亲节 → 选 C。",
                        },
                    ],
                },
            ],
        },
        "reading": {
            "readingMap": "/assets/guides/reading_map-238.png",
            "timeStrategy": [
                {
                    "order": "第 1 顺位 · 仔细阅读",
                    "time": "18–20 分钟",
                    "weight": "10 题 · 占 20% (142分)",
                    "tips": [
                        "先快速读首段、各段首句和尾段，1 分钟把握文章中心。",
                        "主旨题直接选最贴合文章中心的项；细节题用题干专有名词/普通名词/动词回文定位，严格利用「题文同序」原则。",
                        "正确答案 90% 是原文定位句的「同义改写 / 同义替换」，警惕原文原词照搬却偷换主语/逻辑的干扰项！",
                    ],
                },
                {
                    "order": "第 2 顺位 · 长篇阅读匹配",
                    "time": "15 分钟",
                    "weight": "10 题 · 占 10% (71分)",
                    "tips": [
                        "先看大标题、小标题，预测文章内容与作者态度。",
                        "定位词优先级：① 专有名词（人名/地名/数字/年份）→ ② 特殊名词/固定概念 → ③ 动词/极端词/最高级。",
                        "先快速拿下 7–8 道好定位的题，再读剩余段落的段首/段尾/转折因果句查漏补缺；注意有的段落可能对应两题或零题。",
                    ],
                },
                {
                    "order": "第 3 顺位 · 词汇理解（选词填空）",
                    "time": "剩余 5–7 分钟",
                    "weight": "10 题 · 占 5% (35.5分)",
                    "tips": [
                        "第一步：给 15 个备选词标注词性（名/动/形/副）并归类，瞬间把 15 选 1 缩小成 3 选 1！",
                        "历年考频：动词 > 形容词 > 名词 > 副词；动词细分：原形 > 过去式/过去分词 > 现在分词 > 三单。",
                        "空格速判：冠词/介词+___+of → 名词；情态动词/to+___ → 动原；be+___+by/with → 过去分词/形；句子主谓宾已完整 → 副词！",
                    ],
                },
            ],
            "posCheatSheet": [
                {"pos": "名词 (n.)", "suffix": "-tion / -ment / -ness / -ity / -ance / -ship / -ism", "slot": "冠词(a/the)/形容词/物主代词之后；介词 of 之前；及物动词之后作宾语"},
                {"pos": "动词 (v.)", "suffix": "-ize / -ify / -ate / -en；注意三单(-s)、过去式(-ed)、分词(-ing/-ed)", "slot": "主语之后缺谓语；情态动词(may/can/does not)或不定式 to 之后填原形；has/have/be 后填分词"},
                {"pos": "形容词 (adj.)", "suffix": "-al / -ic / -ive / -ous / -able / -ful / -less / -ent", "slot": "名词之前作定语；系动词(be/seem/become/as...as)之后作表语"},
                {"pos": "副词 (adv.)", "suffix": "-ly (nearly 95% 选词副词以 -ly 结尾)", "slot": "句子主谓宾已完全完整时；修饰动词、形容词或整句（常位于动词前后或逗号前）"},
            ],
            "carefulReadingDrills": [
                {
                    "id": "cr_2024_12_1",
                    "badge": "2024年12月 第1套 · 仔细阅读真题",
                    "title": "The Paradox of Horror（为什么人类沉迷恐怖娱乐？）",
                    "recommendedMin": 9,
                    "paragraphs": [
                        {"id": "p1", "text": "Imagine you're an alien sent to Earth to document the behaviour of the mammals inhabiting the planet. You stumble into a movie theatre that's showing the latest Hollywood horror film."},
                        {"id": "p2", "text": "Several dozen humans are gathered together in a dark, undecorated room. They're all staring at a rectangular area on which patterns of light change rapidly."},
                        {"id": "p3", "text": "They are clearly in a state of high arousal. Their heart rate is elevated, they occasionally glance around nervously, and they sometimes jump collectively in their seats, and emit high-pitched warning calls.", "qRef": 46},
                        {"id": "p4", "text": "Eventually, the lights come up and the rectangular screen goes black. The humans stand up and leave the room, chatting and laughing, and showing signs of pleasure."},
                        {"id": "p5", "text": "Why do these humans voluntarily expose themselves to what appears to be a deeply unpleasant experience? And why do they react so strongly to those patterns of light on a screen?"},
                        {"id": "p6", "text": "I am fascinated with the paradox of horror—the strange fact that many people seek out scary entertainment. I think the answer to the puzzle lies in human nature."},
                        {"id": "p7", "text": "My research suggests that we humans evolved to find pleasure in situations that allow us to experience negative emotions in a safe context. You can see these elements of horror in children's games. Take hide-and-seek for example, which is a simulation of a predator-prey interaction. The kid hides and the adult pretends to be a predator, searching for the child while howling like a dangerous beast.", "qRef": 47},
                        {"id": "p8", "text": "This simulation gives the child crucial information about how to avoid becoming prey, and children tend to find that kind of activity deeply satisfying, presumably because it gives them a safe experience of a potentially catastrophic scenario. They find it pleasurable, and pleasure is evolution's way of motivating us toward adaptive behaviour.", "qRef": 48},
                        {"id": "p9", "text": "Horror is pleasurable to many people because it lets us play with negative emotions and develop coping strategies. We learn what it feels like to be truly afraid, and we learn how to handle negative emotion.", "qRef": 49},
                        {"id": "p10", "text": "How, then, does horror work? My research suggests that horror works by exploiting an ancient set of biological defence mechanisms—an evolved fear system, which we share with other animals. But humans are uniquely imaginative, and we use our evolved imagination to travel into virtual worlds that are full of danger."},
                        {"id": "p11", "text": "There are good reasons for watching a horror film, even if you're not a loyal horror fan. If you make it through the film in one piece, you'll probably experience a strong sense of mastery, a sense that you were able to make it through an appalling experience. Anyway, watching a horror film makes you better at handling your own fear, and who knows when that will become critically relevant?", "qRef": 50},
                    ],
                    "questions": [
                        {
                            "num": 46,
                            "q": "The alien finds the audience in the movie theatre clearly in a state of ________.",
                            "options": ["total mindfulness", "extreme excitement", "spiritual elevation", "intense curiosity"],
                            "answer": 1,
                            "paraRef": "p3",
                            "explain": "【定位】第 3 段首句 They are clearly in a state of high arousal。high arousal（高度唤起/兴奋）精准同义替换为 B 项 extreme excitement！C 项利用下一句 heart rate is elevated 制造形近词干扰。",
                        },
                        {
                            "num": 47,
                            "q": "Why do many people seek out scary entertainment, according to the author's research?",
                            "options": [
                                "They gain experience in overcoming horror in real life.",
                                "They find joy in going through simulated horrible experiences.",
                                "They have learned from hide-and-seek as kids the thrill involved.",
                                "They have evolved to gain pleasure in escaping life-threatening situations.",
                            ],
                            "answer": 1,
                            "paraRef": "p7",
                            "explain": "【定位】第 7 段首句：humans evolved to find pleasure in situations that allow us to experience negative emotions in a safe context → find pleasure 对应 find joy，safe context 对应 simulated horrible experiences，选 B。D 项错在“危及生命的情境”，原文强调安全环境。",
                        },
                        {
                            "num": 48,
                            "q": "What do children learn from hide-and-seek?",
                            "options": [
                                "How to avoid falling prey to an attacker.",
                                "How to simulate a predator-prey interaction.",
                                "How to keep themselves from catastrophic errors.",
                                "How to turn a dangerous scenario into a safe one.",
                            ],
                            "answer": 0,
                            "paraRef": "p8",
                            "explain": "【定位】第 8 段首句：This simulation gives the child crucial information about how to avoid becoming prey → 同义替换为 A（avoid falling prey to an attacker）。",
                        },
                        {
                            "num": 49,
                            "q": "Why is horror gratifying to many people?",
                            "options": [
                                "It reminds them of an ancient set of biological defence mechanisms.",
                                "It triggers their imagination to travel into dangerous virtual worlds.",
                                "It allows them to learn what fear feels like and how to tackle it.",
                                "It activates their evolved fear system and their unique fantasy.",
                            ],
                            "answer": 2,
                            "paraRef": "p9",
                            "explain": "【定位】第 9 段：Horror is pleasurable（对应 gratifying）... We learn what it feels like to be truly afraid, and we learn how to handle negative emotion（handle → tackle），选 C！A/B/D 均来自第 10 段讲“恐怖如何起作用（how）”，答非所问。",
                        },
                        {
                            "num": 50,
                            "q": "What will one experience if they watch a horror film through without being hurt?",
                            "options": [
                                "A strong sense of clear relevance.",
                                "A profound sense of good fortune.",
                                "A profound sense of intense relief.",
                                "A strong sense of being in control.",
                            ],
                            "answer": 3,
                            "paraRef": "p11",
                            "explain": "【定位】尾段第 2 句：If you make it through the film in one piece（毫发无伤看完）, you'll probably experience a strong sense of mastery → mastery（掌控感）完美同义替换为 being in control，选 D！",
                        },
                    ],
                },
                {
                    "id": "cr_2023_03_1",
                    "badge": "2023年3月 第1套 · 仔细阅读真题",
                    "title": "Dietary Diversity & Obesity（饮食多样化反而导致肥胖？）",
                    "recommendedMin": 9,
                    "paragraphs": [
                        {"id": "p1", "text": "The suggestion that people should aim for dietary diversity by trying to eat a variety of foods has been a basic public health recommendation for decades in the United States and elsewhere. Now, however, experts are warning that aiming for a diverse diet may actually lead to just eating more calories, and, thus, to obesity. One issue is that people may not interpret \"variety\" the way nutritionists intend. This problem is highlighted by new research conducted by the American Heart Association. Researchers reviewed all the evidence published related to dietary diversity and saw a correlation between dietary diversity and a greater intake of both healthy and unhealthy foods. This had implications for obesity, as researchers found a greater prevalence of obesity amongst people with a greater dietary diversity.", "qRef": 51},
                        {"id": "p2", "text": "One author of the new study explained that their findings contradict standard dietary advice, as most dietary guidelines around the world include a statement of eating a variety of foods. But this advice does not seem to be supported by science, possibly because there is little agreement about the meaning of \"dietary diversity\", which is not clearly and consistently defined. Some experts measure dietary diversity by counting the number of food groups eaten, while others look at the distribution of calories across individual foods, and still others measure how different the foods eaten are from each other.", "qRef": 53},
                        {"id": "p3", "text": "Although the findings of this new study contradict standard dietary advice, they do not come as a surprise to all of the researchers involved. Dr. Rao, one of the study authors, noted that, after 20 years of experience in the field of obesity, he has observed that people who have a regimented lifestyle and diet tend to be thinner and healthier than people with a wide variety of consumption. This anecdotal evidence matches the conclusions of the study, which found no evidence that dietary diversity promotes healthy body weight or optimal eating patterns, and limited evidence shows that eating a variety of foods is actually associated with consuming more calories, poor eating patterns and weight gain. Further, there is some evidence that a greater variety of food options in a single meal may delay people's feeling of fullness and actually increase how much they eat.", "qRef": 54},
                        {"id": "p4", "text": "Based on their findings, the researchers endorse a diet consisting of a limited number of healthy foods such as vegetables, fruits, grains, and poultry. They also recommend that people simultaneously endeavor to restrict consumption of sweets, sugar and red meat. The researchers stress, however, that their dietary recommendations do not imply dietary diversity is never positive, and that, in the past, diversity in diets of whole, unprocessed food may have actually been very beneficial."},
                    ],
                    "questions": [
                        {
                            "num": 51,
                            "q": "What has been a standard piece of dietary advice for decades?",
                            "options": [
                                "People should cultivate a healthy eating habit.",
                                "People should have a well-balanced diet.",
                                "People should diversify what they eat.",
                                "People should limit calorie intake to avoid obesity.",
                            ],
                            "answer": 2,
                            "paraRef": "p1",
                            "explain": "【定位】第 1 段首句：people should aim for dietary diversity by trying to eat a variety of foods has been a basic public health recommendation for decades → 同义改写为 C（diversify what they eat）。",
                        },
                        {
                            "num": 52,
                            "q": "What did the new research by the American Heart Association find?",
                            "options": [
                                "People seeking dietary diversity tend to eat more.",
                                "Big eaters are more likely to become overweight.",
                                "Dietary diversity is positively related to good health.",
                                "Unhealthy food makes people gain weight more easily.",
                            ],
                            "answer": 0,
                            "paraRef": "p1",
                            "explain": "【定位】第 1 段第 4–5 句：美国心脏协会新研究发现 dietary diversity 与 a greater intake of both healthy and unhealthy foods（吃得更多）存在相关性，对应 A 项！",
                        },
                        {
                            "num": 53,
                            "q": "What could help to explain the contradiction between the new findings and the common public health recommendation?",
                            "options": [
                                "Most dietary guidelines around the world contradict one another.",
                                "Conventional wisdom about diet is seldom supported by science.",
                                "The methods researchers use to measure nutrition vary greatly.",
                                "There is little consensus on the definition of dietary diversity.",
                            ],
                            "answer": 3,
                            "paraRef": "p2",
                            "explain": "【定位】第 2 段第 2 句：possibly because there is little agreement about the meaning of \"dietary diversity\" → little agreement 完美替换为 little consensus，meaning 替换为 definition，选 D！",
                        },
                        {
                            "num": 54,
                            "q": "What did Dr. Rao find after 20 years of research on obesity?",
                            "options": [
                                "Dietary diversity promotes healthy body weight.",
                                "Eating patterns and weight gain go hand in hand.",
                                "Diversified food intake may not contribute to health.",
                                "There is no clear definition of optimal eating patterns.",
                            ],
                            "answer": 2,
                            "paraRef": "p3",
                            "explain": "【定位】第 3 段 Dr. Rao 观察到饮食规律有限的人比饮食高度多样化的人更瘦更健康（thinner and healthier），说明多样化饮食未必有助于健康，选 C。",
                        },
                        {
                            "num": 55,
                            "q": "What does the passage say about people who eat a great variety of food?",
                            "options": [
                                "They tend to consume more sweets, sugar and red meat.",
                                "They don't feel they have had enough until they overeat.",
                                "They don't have any problems getting sufficient nutrition.",
                                "They are more likely to eat foods beneficial to their health.",
                            ],
                            "answer": 1,
                            "paraRef": "p3",
                            "explain": "【定位】第 3 段尾句：a greater variety of food options in a single meal may delay people's feeling of fullness and actually increase how much they eat → 延迟饱腹感导致吃过量，同义改写为 B！",
                        },
                    ],
                },
            ],
            "bankedClozeDrills": [
                {
                    "id": "bc_2024_06_1",
                    "badge": "2024年6月 第1套 · 选词填空真题",
                    "title": "How a Rainbow Forms（彩虹与光学折射 · 10 空）",
                    "segments": [
                        "A rainbow is a multi-colored, arc-shaped phenomenon that can appear in the sky. The colors of a rainbow are produced by the reflection and ",
                        {"blank": 26},
                        " of light through water droplets (小滴) present in the atmosphere. An observer may ",
                        {"blank": 27},
                        " a rainbow to be located either near or far away, but this phenomenon is not actually located at any specific spot. Instead, the appearance of a rainbow depends entirely upon the position of the observer in ",
                        {"blank": 28},
                        " to the direction of light. In essence, a rainbow is an ",
                        {"blank": 29},
                        " illusion.\n\nRainbows present a ",
                        {"blank": 30},
                        " made up of seven colors in a specific order. In fact, school children in many English-speaking countries are taught to remember the name \"Roy G. Biv\" as an aid for remembering the colors of a rainbow and their order. \"Roy G. Biv\" ",
                        {"blank": 31},
                        " for: red, orange, yellow, green, blue, indigo, and violet. The outer edge of the rainbow is red, while the inner edge is violet.\n\nA rainbow is formed when light (generally sunlight) passes through water droplets ",
                        {"blank": 32},
                        " in the atmosphere. The light waves change direction as they pass through the water droplets, resulting in two processes: reflection and refraction (折射). When light reflects off a water droplet, it simply ",
                        {"blank": 33},
                        " back in the opposite direction from where it ",
                        {"blank": 34},
                        ". When light refracts, it takes a different direction. Some individuals refer to refracted light as \"bent light waves.\" A rainbow is formed because white light enters the water droplet, where it bends in several different directions. When these bent light waves reach the other side of the water droplet, they reflect back out of the droplet instead of ",
                        {"blank": 35},
                        " passing through the water. Since the white light is separated inside of the water, the refracted light appears as separate colors to the human eye.",
                    ],
                    "bank": [
                        {"key": "A", "word": "bounces", "pos": "v.三单 / n.复", "cn": "弹起，反射"},
                        {"key": "B", "word": "completely", "pos": "adv.", "cn": "完全地，彻底地"},
                        {"key": "C", "word": "dispersion", "pos": "n.", "cn": "散射，色散，传播"},
                        {"key": "D", "word": "eccentric", "pos": "adj. / n.", "cn": "古怪的"},
                        {"key": "E", "word": "hanging", "pos": "v-ing / adj.", "cn": "悬挂着的"},
                        {"key": "F", "word": "optical", "pos": "adj.", "cn": "视觉的，光学的"},
                        {"key": "G", "word": "originates", "pos": "v.三单", "cn": "起源于"},
                        {"key": "H", "word": "perceive", "pos": "v.原形", "cn": "察觉，认为"},
                        {"key": "I", "word": "permeates", "pos": "v.三单", "cn": "弥漫，渗透"},
                        {"key": "J", "word": "ponder", "pos": "v.原形", "cn": "沉思，琢磨"},
                        {"key": "K", "word": "preceding", "pos": "v-ing / adj.", "cn": "先前的，在……之前"},
                        {"key": "L", "word": "recklessly", "pos": "adv.", "cn": "鲁莽地"},
                        {"key": "M", "word": "relation", "pos": "n.", "cn": "联系，关系"},
                        {"key": "N", "word": "spectrum", "pos": "n.", "cn": "光谱，范围"},
                        {"key": "O", "word": "stands", "pos": "v.三单 / n.复", "cn": "代表(stand for)，站立"},
                    ],
                    "answers": {
                        "26": {"key": "C", "explain": "and 前是名词 reflection，后是 of，空缺名词；光线经水滴反射与“散射/色散”，选 C dispersion。"},
                        "27": {"key": "H", "explain": "情态动词 may 后填动词原形；结合后文 but 转折，表示观察者可能“认为/察觉”彩虹在近处或远处，选 H perceive。"},
                        "28": {"key": "M", "explain": "固定搭配 in relation to（与……相关/相对于），填名词 relation。"},
                        "29": {"key": "F", "explain": "an + ___ + illusion(名词) 需元音音素开头的形容词；optical illusion 为高频搭配“视错觉/光学错觉”，选 F。"},
                        "30": {"key": "N", "explain": "present a + 单数名词；由七种颜色按序组成的“光谱”，选 N spectrum。"},
                        "31": {"key": "O", "explain": "主语单数 + ___ + for；固定短语 stand for（代表），用三单 stands，选 O。"},
                        "32": {"key": "E", "explain": "water droplets 后缺后置定语，“悬挂在大气中的水滴”为主动关系，填现在分词 E hanging。"},
                        "33": {"key": "A", "explain": "it simply + 动词三单 + back；光线从水滴表面“弹射/反射”回来，选 A bounces。"},
                        "34": {"key": "G", "explain": "where it + 动词三单；从光线“起源/发出”的相反方向弹回，选 G originates。"},
                        "35": {"key": "B", "explain": "instead of + 副词 + passing through；不是“完全”穿过水滴，选 B completely。"},
                    },
                    "translation": "彩虹是一种出现在空中的多色弧形现象，其色彩由光线穿过大气水滴时的反射和散射产生。观察者可能觉得彩虹在近处或远处，但实际上它并不位于任何固定地点，完全取决于观察者相对于光线方向的位置。本质上，彩虹是一种视觉错觉。彩虹呈现按特定顺序排列的七色光谱，英语国家儿童常用“Roy G. Biv”记住红橙黄绿蓝靛紫的顺序。当光线穿过悬在大气中的水滴时发生反射与折射；弯曲的光波到达水滴另一侧时反射出去，而非完全穿过水滴，因此折射光向人眼呈现出分离的色彩。",
                },
                {
                    "id": "bc_2023_06_1",
                    "badge": "2023年6月 第1套 · 选词填空真题",
                    "title": "Dog Intelligence（狗的智力真的超群吗？ · 10 空）",
                    "segments": [
                        "Scientists recently examined studies on dog intelligence and compared them with research into the minds of other intelligent animals. The researchers found that dogs are among the more intelligent carnivores (食肉动物), social hunters and domestic animals, but that their intelligence does not ",
                        {"blank": 26},
                        " other intelligent animals in any of those categories. Though a significant body of research has examined dog cognition ",
                        {"blank": 27},
                        ", the authors of this new study found little to warrant the ",
                        {"blank": 28},
                        " of work that has been devoted to the topic.\n\nStephen Lea, lead author of the new study, argues that many researchers seem to have designed their studies to ",
                        {"blank": 29},
                        " how clever dogs are, rather than simply to study dogs' brains. Lea and a colleague examined more than 300 studies of dog cognition, comparing the studies' results with those from research into other animals. The researchers made specific comparisons between the different species in different categories of intelligence. These comparisons ",
                        {"blank": 30},
                        " that dogs are intelligent, but their intelligence is not as ",
                        {"blank": 31},
                        " as some researchers might have believed.\n\nIn many areas, though, comparisons were not possible. For example, the researchers noted that both dogs and cats are known to be able to recognize and ",
                        {"blank": 32},
                        " human voices. But the investigators could not find any data to indicate which species can remember a greater number of ",
                        {"blank": 33},
                        " human voices, so it was impossible to compare the two on that front. However, not all researchers agree ",
                        {"blank": 34},
                        " with the findings of this study. Zachary Silver, an American researcher, believes the authors of the new study ",
                        {"blank": 35},
                        " the idea that an excessive amount of research has been devoted to dogs, as the field of dog cognition is young, and there is much to be learned about how dogs think.",
                    ],
                    "bank": [
                        {"key": "A", "word": "affirmed", "pos": "v.过去式", "cn": "确认，证实"},
                        {"key": "B", "word": "approximately", "pos": "adv.", "cn": "大概，大约"},
                        {"key": "C", "word": "completely", "pos": "adv.", "cn": "彻底地，完全地"},
                        {"key": "D", "word": "differentiate", "pos": "v.原形", "cn": "区分，辨别"},
                        {"key": "E", "word": "distinct", "pos": "adj.", "cn": "截然不同的"},
                        {"key": "F", "word": "domain", "pos": "n.", "cn": "领域，范围"},
                        {"key": "G", "word": "formidable", "pos": "adj.", "cn": "令人惊叹的，难对付的"},
                        {"key": "H", "word": "outperformed", "pos": "v.过去式", "cn": "胜过，表现优于"},
                        {"key": "I", "word": "overstated", "pos": "v.过去式", "cn": "夸大，言过其实"},
                        {"key": "J", "word": "pledge", "pos": "n. / v.原形", "cn": "保证，誓言"},
                        {"key": "K", "word": "previously", "pos": "adv.", "cn": "先前，以前"},
                        {"key": "L", "word": "prospective", "pos": "adj.", "cn": "有望的，潜在的"},
                        {"key": "M", "word": "prove", "pos": "v.原形", "cn": "证明，证实"},
                        {"key": "N", "word": "surpass", "pos": "v.原形", "cn": "超越，胜过"},
                        {"key": "O", "word": "volume", "pos": "n.", "cn": "量，额，体积"},
                    ],
                    "answers": {
                        "26": {"key": "N", "explain": "does not 后填动词原形；结合 but 转折，狗虽聪明但智力并未“超越”其他聪明动物，选 N surpass。"},
                        "27": {"key": "K", "explain": "从句主谓宾完整，逗号前填副词；与后文 this new study 形成新旧对比，选 K previously（先前）。"},
                        "28": {"key": "O", "explain": "the + 名词 + of work，呼应前文 a significant body of research（大量研究），固定表达 the volume of work，选 O。"},
                        "29": {"key": "M", "explain": "to + 及物动词原形 + how clever dogs are；许多研究者设计实验是为了“证明”狗有多聪明，选 M prove。"},
                        "30": {"key": "A", "explain": "主语 These comparisons 后缺过去式谓语；这些比较“证实”狗确实聪明，选 A affirmed。"},
                        "31": {"key": "G", "explain": "not as + 形容词原级 + as；但它们的智力不像部分学者认为的那样“惊人/出众”，选 G formidable。"},
                        "32": {"key": "D", "explain": "recognize and + 动词原形，狗和猫都能识别并“区分”人类声音，选 D differentiate。"},
                        "33": {"key": "E", "explain": "a greater number of + 形容词 + human voices；与上句 differentiate 呼应，记住更多“不同的”人声，选 E distinct。"},
                        "34": {"key": "C", "explain": "agree + 副词 + with；并非所有研究者都“完全”同意这项发现，选 C completely。"},
                        "35": {"key": "I", "explain": "主语 authors 后缺过去式动词；他认为作者“夸大了”对狗研究过多的说法，选 I overstated。"},
                    },
                    "translation": "科学家近期梳理了关于狗智力的研究，并与其它聪明动物对比。研究发现，狗虽位列较聪明的食肉动物与家养动物，但并未在任何类别中超越其他聪明动物。尽管此前已有大量研究，新研究作者认为这些成果并不足以证明投入如此巨量研究工作的合理性。不过并非所有学者都完全同意这一结论，有研究者认为作者夸大了“研究过度”的观点。",
                },
                {
                    "id": "bc_2019_12_2",
                    "badge": "2019年12月 第2套 · 名师带练",
                    "title": "Diet & Brain Function（高脂高糖饮食如何损害大脑 · 10 空）",
                    "segments": [
                        "When considering risk factors associated with serious chronic diseases, we often think about health indicators such as cholesterol, blood pressure, and body weight. But poor diet and physical inactivity also each increase the risk of heart disease and have a role to play in the development of some cancers. Perhaps worse, the ",
                        {"blank": 26},
                        " effects of an unhealthy diet and insufficient exercise are not limited to your body. Recent research has also shown that ",
                        {"blank": 27},
                        " in a high-fat and high-sugar diet may have negative effects on your brain, causing learning and memory ",
                        {"blank": 28},
                        ".\n\nStudies have found obesity is associated with impairments in cognitive functioning, as ",
                        {"blank": 29},
                        " by a range of learning and memory tests, such as the ability to remember a list of words presented some minutes or hours earlier. There is also a growing body of evidence that diet-induced cognitive impairments can emerge ",
                        {"blank": 30},
                        "—within weeks or even days. For example, one study found healthy adults ",
                        {"blank": 31},
                        " to a high-fat diet for five days showed impaired attention, memory, and mood compared with a low-fat diet control group. Another study also found eating a high-fat and high-sugar breakfast each day for as little as four days resulted in problems with learning and memory ",
                        {"blank": 32},
                        " to those observed in overweight and obese individuals.\n\nBody weight was not hugely different between the groups eating a healthy diet and those on high-fat and sugar diets. So this shows negative ",
                        {"blank": 33},
                        " of poor dietary intake can occur even when body weight has not changed ",
                        {"blank": 34},
                        ". Thus, body weight is not always the best indicator of health and a thin person still needs to eat well and exercise ",
                        {"blank": 35},
                        ".",
                    ],
                    "bank": [
                        {"key": "A", "word": "assessed", "pos": "v-ed", "cn": "评估，评定"},
                        {"key": "B", "word": "assigned", "pos": "v-ed", "cn": "分配，分派"},
                        {"key": "C", "word": "consequences", "pos": "n.复", "cn": "后果，结果"},
                        {"key": "D", "word": "conspicuously", "pos": "adv.", "cn": "显著地，明显地"},
                        {"key": "E", "word": "deficits", "pos": "n.复", "cn": "缺陷，障碍，赤字"},
                        {"key": "F", "word": "designated", "pos": "v-ed", "cn": "指派，选定"},
                        {"key": "G", "word": "detrimental", "pos": "adj.", "cn": "有害的，不利的"},
                        {"key": "H", "word": "digestion", "pos": "n.", "cn": "消化"},
                        {"key": "I", "word": "excelling", "pos": "v-ing", "cn": "擅长，胜过"},
                        {"key": "J", "word": "indulging", "pos": "v-ing", "cn": "沉迷于(indulge in)"},
                        {"key": "K", "word": "loopholes", "pos": "n.复", "cn": "漏洞，空子"},
                        {"key": "L", "word": "rapidly", "pos": "adv.", "cn": "迅速地，快速地"},
                        {"key": "M", "word": "redundant", "pos": "adj.", "cn": "多余的，被裁员的"},
                        {"key": "N", "word": "regularly", "pos": "adv.", "cn": "有规律地，定期地"},
                        {"key": "O", "word": "similar", "pos": "adj.", "cn": "相似的(similar to)"},
                    ],
                    "answers": {
                        "26": {"key": "G", "explain": "the + 形容词 + effects，结合 Perhaps worse 选负面形容词 G detrimental（有害的）。"},
                        "27": {"key": "J", "explain": "that 从句缺主语 + 介词 in；固定搭配 indulge in（沉迷于高脂高糖饮食），用动名词 J indulging。"},
                        "28": {"key": "E", "explain": "learning and memory + 名词；表示学习和记忆功能“障碍/缺陷”，选 E deficits。"},
                        "29": {"key": "A", "explain": "as + 过去分词 + by tests；由一系列学习和记忆测试所“评估”出的，选 A assessed。"},
                        "30": {"key": "L", "explain": "不及物动词 emerge 后填副词；破折号后“几周甚至几天内”提示出现速度极快，选 L rapidly。"},
                        "31": {"key": "B", "explain": "healthy adults + 过去分词 + to a high-fat diet；实验中“被分配”到高脂饮食组的成年人，选 B assigned。"},
                        "32": {"key": "O", "explain": "problems + 形容词 + to those...；固定搭配 similar to（与……相似），选 O similar。"},
                        "33": {"key": "C", "explain": "negative + 复数名词 + of poor dietary intake；不良饮食的负面“后果”，选 C consequences。"},
                        "34": {"key": "D", "explain": "has not changed + 副词；即便体重并未“显著地”改变，负面后果依然会发生，选 D conspicuously。"},
                        "35": {"key": "N", "explain": "exercise + 副词；瘦人仍需合理饮食并“定期/有规律地”锻炼，选 N regularly。"},
                    },
                    "translation": "不良饮食和缺乏运动不仅增加心脏病与癌症风险，其有害影响还不止于身体。研究表明，沉迷高脂高糖饮食会对大脑产生负面影响，造成学习与记忆障碍。这种饮食诱发的认知受损往往在数周甚至数天内迅速显现。即使体重并未显著变化，不良饮食的负面后果同样会出现，因此瘦人仍需吃好并规律锻炼。",
                },
            ],
            "synonymPairs": [
                {"id": "sp_01", "original": "high arousal", "option": "extreme excitement", "cn": "高度兴奋/唤起", "source": "2024.12 仔细阅读"},
                {"id": "sp_02", "original": "find pleasure in a safe context", "option": "find joy in simulated experiences", "cn": "在模拟情境中找到乐趣", "source": "2024.12 仔细阅读"},
                {"id": "sp_03", "original": "avoid becoming prey", "option": "avoid falling prey to an attacker", "cn": "避免成为猎物", "source": "2024.12 仔细阅读"},
                {"id": "sp_04", "original": "handle negative emotion", "option": "tackle fear", "cn": "应对恐惧/负面情绪", "source": "2024.12 仔细阅读"},
                {"id": "sp_05", "original": "a strong sense of mastery", "option": "a strong sense of being in control", "cn": "强烈的掌控感", "source": "2024.12 仔细阅读"},
                {"id": "sp_06", "original": "aim for dietary diversity", "option": "diversify what they eat", "cn": "饮食多样化", "source": "2023.03 仔细阅读"},
                {"id": "sp_07", "original": "basic public health recommendation", "option": "standard piece of dietary advice", "cn": "标准公共健康建议", "source": "2023.03 仔细阅读"},
                {"id": "sp_08", "original": "little agreement about the meaning", "option": "little consensus on the definition", "cn": "对定义缺乏共识", "source": "2023.03 仔细阅读"},
                {"id": "sp_09", "original": "delay people's feeling of fullness", "option": "don't feel they have had enough", "cn": "延迟饱腹感", "source": "2023.03 仔细阅读"},
                {"id": "sp_10", "original": "pushed to the brink of extinction", "option": "on the verge of dying out", "cn": "濒临灭绝", "source": "《就这样过六级》例题"},
                {"id": "sp_11", "original": "hundreds of online user reviews", "option": "numerous comments users put online", "cn": "大量在线用户评论", "source": "2024.06 听力"},
                {"id": "sp_12", "original": "10 percent sugar", "option": "one-tenth of it is sugar", "cn": "十分之一是糖", "source": "2024.06 听力"},
                {"id": "sp_13", "original": "relatively unheard-of", "option": "relatively unknown to the outside", "cn": "相对不为人知", "source": "2024.06 听力"},
                {"id": "sp_14", "original": "revitalized our local economy", "option": "boost the local economy", "cn": "振兴/促进当地经济", "source": "2024.06 听力"},
                {"id": "sp_15", "original": "biologically programmed", "option": "genetically determined", "cn": "天生基因决定", "source": "2024.06 听力"},
                {"id": "sp_16", "original": "is very different from", "option": "differs from", "cn": "与……不同", "source": "2024.06 听力"},
                {"id": "sp_17", "original": "economically prepared", "option": "economically able", "cn": "具备经济能力", "source": "2024.06 听力"},
                {"id": "sp_18", "original": "would be different in the context of", "option": "may not apply to", "cn": "可能不适用于", "source": "2024.06 听力"},
                {"id": "sp_19", "original": "a significant body of research", "option": "the volume of work", "cn": "大量研究工作", "source": "2023.06 选词填空"},
                {"id": "sp_20", "original": "impairments in cognitive functioning", "option": "learning and memory deficits", "cn": "认知与记忆障碍", "source": "2019.12 选词填空"},
                {"id": "sp_21", "original": "detrimental effects", "option": "negative consequences", "cn": "有害后果", "source": "六级高频替换"},
                {"id": "sp_22", "original": "alleviate loneliness", "option": "ease / relieve isolation", "cn": "缓解孤独感", "source": "《就这样过六级》选词"},
                {"id": "sp_23", "original": "ascribe traits to objects", "option": "attribute qualities to gadgets", "cn": "把特征赋予物品", "source": "《就这样过六级》选词"},
                {"id": "sp_24", "original": "halt or control", "option": "curb / restrict / contain", "cn": "遏制/控制", "source": "六级高频替换"},
            ],
        },
    }


def main():
    data = build_data()
    # Validate all image paths exist under public/
    pub = BASE / "public"
    for p in [
        data["writingTranslation"]["writingMap"],
        data["writingTranslation"]["translationMap"],
        data["listening"]["listeningMap"],
        data["reading"]["readingMap"],
    ]:
        full = pub / p.lstrip("/")
        assert full.exists(), f"Missing image asset: {full}"

    # Validate cloze answers match segments and bank keys
    for bc in data["reading"]["bankedClozeDrills"]:
        blanks = [str(s["blank"]) for s in bc["segments"] if isinstance(s, dict)]
        bank_keys = {b["key"] for b in bc["bank"]}
        assert len(blanks) == 10, f"{bc['id']} expected 10 blanks, got {len(blanks)}"
        for b in blanks:
            assert b in bc["answers"], f"{bc['id']} missing answer for {b}"
            assert bc["answers"][b]["key"] in bank_keys, f"{bc['id']} invalid key for {b}"

    # Validate listening & careful reading answer indices
    for ls in data["listening"]["drills"]:
        for q in ls["questions"]:
            assert 0 <= q["answer"] < len(q["options"])
    for cr in data["reading"]["carefulReadingDrills"]:
        p_ids = {p["id"] for p in cr["paragraphs"]}
        for q in cr["questions"]:
            assert 0 <= q["answer"] < len(q["options"])
            assert q["paraRef"] in p_ids

    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size:,} bytes)")
    print(
        f"Summary: golden={len(data['writingTranslation']['goldenSentences'])}, "
        f"writingPrompts={len(data['writingTranslation']['writingPrompts'])}, "
        f"transTasks={len(data['writingTranslation']['translationTasks'])}, "
        f"phrases={len(data['writingTranslation']['highFreqPhrases'])}, "
        f"listeningDrills={len(data['listening']['drills'])}, "
        f"carefulReading={len(data['reading']['carefulReadingDrills'])}, "
        f"bankedCloze={len(data['reading']['bankedClozeDrills'])}, "
        f"synonyms={len(data['reading']['synonymPairs'])}"
    )


if __name__ == "__main__":
    main()
