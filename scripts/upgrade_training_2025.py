#!/usr/bin/env python3
"""
Upgrade public/training_data.json by appending verified 2025.12 Set 1 real exam
drills (Writing, Translation, 3 Listening drills, Careful Reading, Banked Cloze,
AND brand-new Long Reading Section B matching 10Q) + 《专项预测》 hot topics!
"""
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "scripts"))
import build_training_data as base_builder

OUT = BASE / "public" / "training_data.json"


def upgrade():
    data = base_builder.build_data()

    # 1. Prepend 2025.12 Set 1 + 《专项预测》 hot writing prompts
    new_writing = [
        {
            "id": "wp_2025_12_1",
            "badge": "🔥 最新真题 · 2025年12月 第1套",
            "title": "为中国梦奋斗的同时，年轻人有更多机会实现自我价值",
            "directions": "Directions: For this part, you are allowed 30 minutes to write an essay that begins with the sentence \"While striving for the Chinese Dream, young people enjoy more opportunities to realize their self-worth.\" You can make comments, cite examples or use your personal experiences to develop your essay. You should write at least 150 words but no more than 200 words. You should copy the sentence given in quotes at the beginning of your essay.",
            "requiredOpening": "While striving for the Chinese Dream, young people enjoy more opportunities to realize their self-worth.",
            "outline": [
                "第一段：抄写给定首句 + 点明这份机遇既是新时代馈赠，也是青年肩负的使命（not only... but also... + 现在分词 inspiring...）。",
                "第二段：三维度展开——首先科技进步与产业升级在 AI/新能源等新兴领域创造大量岗位；其次国家创业补贴政策助力职业抱负；最后国家对乡村和偏远地区教育的大力扶持吸引青年投身基层。",
                "第三段：呼吁将个人梦想与国家发展紧密联系（it's my belief that... + not only... but also...）。",
            ],
            "modelParagraphs": [
                {
                    "en": "While striving for the Chinese Dream, young people enjoy more opportunities to realize their self-worth. It is not only a gift from the new era but also a mission shouldered by the youth, inspiring us to move forward.",
                    "cn": "在为中国梦而奋斗的同时，年轻人拥有更多机会实现自我价值。这份机遇不仅是新时代的馈赠，也是年轻人肩负的使命，激励着我们前行。",
                },
                {
                    "en": "Under the Chinese Dream, youngsters have abundant development opportunities. Firstly, technological advancement and industrial upgrading have created a large number of jobs in emerging fields such as AI and new energy, providing a broad stage for young people. Secondly, various entrepreneurship subsidy policies pave the way for young people and help them achieve their career aspirations. Lastly, the state's vigorous support for education in rural and remote areas has attracted many young people to devote themselves to this cause and pursue the careers they love.",
                    "cn": "在中国梦的背景下，年轻人拥有丰富的发展机遇。首先，技术进步与产业升级在人工智能、新能源等新兴领域创造了大量岗位；其次，各种创业补贴政策为年轻人铺路；最后，国家对乡村与偏远地区教育的大力扶持吸引了许多青年投身基层事业。",
                },
                {
                    "en": "As the hope of the new era, it is my belief that we should closely link personal dreams with the development of the country. In this way, we will not only achieve our own life goals but also contribute our wisdom and strength to the nation's progress.",
                    "cn": "作为新时代的希望，我认为我们应该把个人梦想与国家发展紧密相连。这样，我们既能实现人生目标，也能为国家进步贡献智慧与力量。",
                },
            ],
        },
        {
            "id": "wp_pred_involution",
            "badge": "专项预测 · 高频社会热点",
            "title": "如何应对“内卷”现象 (Involution)",
            "directions": "Directions: For this part, you are allowed 30 minutes to write an essay that begins with the sentence \"In modern society, the phenomenon of involution has reached an unprecedented intensity.\" You can make comments, cite examples or use your personal experiences to develop your essay. You should write at least 150 words but no more than 200 words.",
            "requiredOpening": "In modern society, the phenomenon of involution has reached an unprecedented intensity.",
            "outline": [
                "第一段：抄写首句 + 点明越来越多的人卷入无休止的竞争（relentless competition）。",
                "第二段：给出两条实操破解策略——制定匹配自身能力的个性化目标（personalized objectives）+ 保持乐观平衡心态（optimistic mindset），坦然看待成败。",
                "第三段：总结积极心态与追随真正兴趣是破局之道，呼吁以乐观和自强拥抱未来。",
            ],
            "modelParagraphs": [
                {
                    "en": "In modern society, the phenomenon of involution has reached an unprecedented intensity. Over the past few years, there has been a striking surge in the number of individuals caught up in relentless competition.",
                    "cn": "在当代社会，内卷现象的激烈程度达到了前所未有的水平。过去几年，卷入无休止竞争的人数激增。",
                },
                {
                    "en": "Two viable strategies can be employed to alleviate this issue. Firstly, individuals should establish personalized objectives. To navigate involution in a beneficial manner, it is essential to formulate goals that align with one's unique capabilities, undeterred by the actions of others. Secondly, maintaining an optimistic mindset is crucial. Regardless of the degree of effort exerted, it is unrealistic to expect consistent triumphs in every endeavor. Coping with involution necessitates cultivating a balanced attitude towards both success and failure.",
                    "cn": "可以采取两条可行策略缓解这一问题。首先，制定符合自身独特能力的个性化目标，不被他人节奏干扰；其次，保持乐观心态，培养面对成败的平衡态度。",
                },
                {
                    "en": "In conclusion, fostering a positive mindset and pursuing one's genuine interests represent two effective methods for dealing with involution in modern society. Now is the prime time for us to embrace the future with optimism and self-reliance.",
                    "cn": "总之，培养积极心态和追求真正兴趣是应对内卷的两大良策。现在正是我们以乐观和自强拥抱未来的最佳时机。",
                },
            ],
        },
        {
            "id": "wp_pred_hanfu",
            "badge": "专项预测 · 文化自信热点",
            "title": "从“汉服热”看青年人的文化归属感",
            "directions": "Directions: For this part, you are allowed 30 minutes to write an essay that begins with the sentence \"In recent years, traditional Chinese clothing, Hanfu, has been deeply loved by young people.\" You can make comments, cite examples or use your personal experiences to develop your essay. You should write at least 150 words but no more than 200 words.",
            "requiredOpening": "In recent years, traditional Chinese clothing, Hanfu, has been deeply loved by young people.",
            "outline": [
                "第一段：抄写首句 + 点明穿汉服游古城、过传统节已成为青年了解历史与表达文化自信的直接方式。",
                "第二段：三点剖析原因——身份认同（identity recognition）、传统与现代融合的“新中式”审美创新（New Chinese Style）、年轻一代不再盲目崇洋而从传统文化寻找精神归属。",
                "第三段：升华到国际舞台上的文化叙事（cultural storytelling），汉服热不是盲目复古而是面向未来的自信重塑。",
            ],
            "modelParagraphs": [
                {
                    "en": "In recent years, traditional Chinese clothing, Hanfu, has been deeply loved by young people. Wearing Hanfu to visit ancient cities and participating in traditional festival celebrations have become direct ways to learn about history and express cultural confidence.",
                    "cn": "近年来，中国传统服饰汉服深受年轻人喜爱。穿汉服游览古城、参与传统节庆已成为他们了解历史、表达文化自信的直接方式。",
                },
                {
                    "en": "There are three main reasons behind this phenomenon. Firstly, for young Chinese, wearing Hanfu serves as a powerful act of identity recognition, strengthening their cultural grounding. Secondly, it represents an aesthetic innovation, blending historical styles with contemporary fashion, as seen in the popular \"New Chinese Style\". Most importantly, the younger generation no longer blindly pursues foreign cultures but instead seeks a sense of spiritual belonging in traditional culture.",
                    "cn": "这一现象背后有三大原因：首先，穿汉服是有力的身份认同；其次，它代表融合历史与时尚的“新中式”审美创新；最重要的是，年轻一代不再盲目崇洋，而是在传统文化中寻找精神归属。",
                },
                {
                    "en": "Globally, when young people wear Hanfu at international events, it becomes a dynamic form of cultural storytelling. Ultimately, the Hanfu enthusiasm is not a blind return to the past, but a confident reinterpretation of cultural heritage for the future.",
                    "cn": "在国际场合，年轻人身穿汉服成为生动的文化叙事。归根结底，汉服热并非盲目复古，而是面向未来对文化遗产的自信诠释。",
                },
            ],
        },
    ]
    data["writingTranslation"]["writingPrompts"] = new_writing + data["writingTranslation"]["writingPrompts"]

    # 2. Prepend 2025.12 Set 1 + 《专项预测》 hot translation tasks
    new_trans = [
        {
            "id": "tr_2025_12_1",
            "badge": "🔥 最新真题 · 2025年12月 第1套",
            "title": "尊老传统美德与长者食堂（社会民生）",
            "chinese": "尊老是中华民族的传统美德，深深植根于中国人的思想和行为中，是人们普遍遵守的行为规范和社会准则。在当今的中国，这种美德得到广泛传承。社会各界积极营造敬老助老的社会氛围。为老年人提供便利服务已成为社会共识，例如社区专门开设长者食堂，公共场所配置优先座位。政府还出台了一系列政策，为老年人的权益提供有力保障。尊老是社会和谐与发展的重要基石，有助于培育良好的社会氛围，推动整个社会文明进步。",
            "keywords": [
                {"cn": "尊老", "en": "respecting the elderly"},
                {"cn": "中华民族传统美德", "en": "a traditional virtue of the Chinese nation"},
                {"cn": "深深植根于", "en": "deeply rooted in"},
                {"cn": "行为规范和社会准则", "en": "code of conduct and social norm"},
                {"cn": "广泛传承", "en": "extensively carried forward"},
                {"cn": "社会各界", "en": "all sectors of society"},
                {"cn": "社会共识", "en": "a social consensus"},
                {"cn": "长者食堂", "en": "canteens for senior citizens"},
                {"cn": "优先座位", "en": "priority seats"},
                {"cn": "重要基石", "en": "an important cornerstone"},
            ],
            "sentenceHints": [
                "句1：拆成两句更地道！第一句点明 Respecting the elderly is a traditional virtue...；第二句用过去分词 Deeply rooted in... 作状语。",
                "句2：“得到广泛传承”用现在完成被动 has been extensively carried forward。",
                "句3：“积极营造”用现在进行时 All sectors of society are actively fostering...。",
                "句4：主句用现在完成时 has become a social consensus；举例单独成句，长者食堂用主动 have set up，优先座位用被动 have been installed。",
                "句5–6：用 to effectively safeguard... 表目的；尾句用 helping to cultivate... and propel... 分词作伴随状语。",
            ],
            "refHigh": "Respecting the elderly is a traditional virtue of the Chinese nation. Deeply rooted in the minds and behaviors of the Chinese people, it serves as a widely observed code of conduct and social norm. In China today, this virtue has been extensively carried forward. All sectors of society are actively fostering a social atmosphere that values and supports the elderly. Providing convenient services for senior citizens has become a social consensus. For instance, communities have specially set up canteens for senior citizens, and priority seats have been installed in public places. The government has also introduced a series of policies to effectively safeguard the rights and interests of the elderly. Respecting the elderly is an important cornerstone of social harmony and development, helping to cultivate a positive social atmosphere and propel the progress of social civilization as a whole.",
            "refBasic": "Respecting old people is a traditional virtue of the Chinese nation. It is deeply rooted in Chinese people's thoughts and actions, and it is a widely followed rule of behavior and social standard. In today's China, this virtue has been widely passed down. All parts of society are actively creating an atmosphere of respecting and helping the elderly. Providing convenient services for old people has become a shared belief in society. For example, communities have opened canteens for old people, and public places have set up priority seats. The government has also made a series of policies to strongly protect the rights and interests of old people. Respecting the elderly is an important foundation for social harmony and development, which helps build a good social atmosphere and promote the progress of society.",
        },
        {
            "id": "tr_pred_humanoid",
            "badge": "专项预测 · 科技前沿热点",
            "title": "全球首个人形机器人马拉松",
            "chinese": "全球首个人形机器人马拉松比赛在北京举办。这场赛事不仅是一次技术的展示，更是对人形机器人运动能力的一次全面考验。参赛的机器人形态各异，却都具备高度先进的运动控制能力，能稳定奔跑，巧妙应对复杂的路况。从蹒跚学步到完成半马挑战，每一步跨越都凝聚着科技创新。从实验室到马拉松赛道，不仅检验了机器人性能，更彰显我国在人形机器人领域从理论研究到实际应用的跨越，为迈向更广阔的产业应用筑牢根基。",
            "keywords": [
                {"cn": "人形机器人马拉松", "en": "humanoid robot marathon"},
                {"cn": "技术的展示", "en": "a showcase of technology"},
                {"cn": "运动控制能力", "en": "motion control capabilities"},
                {"cn": "复杂路况", "en": "complex road conditions"},
                {"cn": "蹒跚学步", "en": "first tentative steps"},
                {"cn": "理论研究到实际应用", "en": "from theoretical research to practical application"},
                {"cn": "筑牢根基", "en": "lay a solid foundation for"},
            ],
            "sentenceHints": [
                "句1：过去举办用一般过去被动 was held in Beijing。",
                "句2：用 not only ... but also ... 衔接“技术展示”与“全面考验”。",
                "句3：用 vary in appearance, yet they all possess... 体现转折，后接 enabling them to run stably... 分词表结果。",
                "句4–5：From ... to ... 结构对称工整，末尾用 laying a solid foundation for broader industrial applications 收尾。",
            ],
            "refHigh": "The world's first humanoid robot marathon was held in Beijing. This event is not only a showcase of technology but also a comprehensive test of the locomotive capabilities of humanoid robots. The robots participating in the event vary in appearance, yet they all possess highly advanced motion control capabilities, enabling them to run stably and skillfully navigate complex road conditions. From their first tentative steps to the completion of the half-marathon challenge, every stride forward embodies scientific and technological innovation. The transition from the laboratory to the marathon track not only tests the performance of the robots but also demonstrates China's leap from theoretical research to practical application in the field of humanoid robots, laying a solid foundation for broader industrial applications.",
            "refBasic": "The world's first humanoid robot marathon was held in Beijing. This race is not only a display of technology, but also a full test of humanoid robots' movement abilities. Although the robots look different from each other, they all have advanced control abilities, so they can run smoothly and deal with complex road conditions well. From taking their first unsteady steps to finishing the half-marathon, every step shows technological innovation. Moving from the lab to the marathon track not only tests how well the robots work, but also shows China's big step from theory to real-world use in this field, building a strong base for wider industry use.",
        },
        {
            "id": "tr_pred_low_altitude",
            "badge": "专项预测 · 新质生产力热点",
            "title": "低空经济（战略性新兴产业）",
            "chinese": "随着科技创新的发展，低空经济正成为培育发展新动能的重要力量。低空经济主要指利用1000米以下的空域资源，通过无人机、直升机等载具，开展交通、物流、农业、旅游等多样化场景应用的经济模式。作为战略性新兴产业，低空经济产业链条长，涵盖航空器研发制造、低空飞行基础设施建设运营、飞行服务保障等各产业，对构建现代产业体系具有重要作用。到2030年，低空经济有望形成万亿级市场规模，成为我国经济发展中极具活力与潜力的新兴力量。",
            "keywords": [
                {"cn": "低空经济", "en": "the low-altitude economy"},
                {"cn": "培育发展新动能", "en": "fostering new drivers of development"},
                {"cn": "空域资源", "en": "airspace resources"},
                {"cn": "战略性新兴产业", "en": "a strategic emerging industry"},
                {"cn": "产业链条长", "en": "has a long industrial chain"},
                {"cn": "研发制造", "en": "research, development, and manufacturing"},
                {"cn": "万亿级市场规模", "en": "a market size of one trillion yuan"},
            ],
            "sentenceHints": [
                "句1：With the development of... 作状语，正成为用现在进行时 is emerging as。",
                "句2：refers to an economic model that utilizes airspace resources below 1,000 meters...",
                "句3：As a strategic emerging industry 起首，用 covering... 非谓语列举三大环节。",
                "句4：By 2030 配 is expected to reach a market size of one trillion yuan。",
            ],
            "refHigh": "With the development of scientific and technological innovation, the low-altitude economy is emerging as an important force in fostering new drivers of development. The low-altitude economy mainly refers to an economic model that utilizes airspace resources below 1,000 meters and conducts diverse scenario applications such as transportation, logistics, agriculture, and tourism through vehicles like drones and helicopters. As a strategic emerging industry, the low-altitude economy has a long industrial chain, covering various industries including the research, development, and manufacturing of aircraft, the construction and operation of low-altitude flight infrastructure, and flight service support. It plays a crucial role in building a modern industrial system. By 2030, the low-altitude economy is expected to reach a market size of one trillion yuan, becoming a dynamic and promising emerging force in China's economic development.",
            "refBasic": "With the growth of science and technology innovation, the low-altitude economy is becoming an important force for creating new growth engines. It mainly means an economic model that uses airspace below 1,000 meters and uses drones and helicopters for transport, delivery, farming, and tourism. As a key new industry, it has a long industry chain covering aircraft design and making, flight facilities, and flight services, playing an important role in building a modern industrial system. By 2030, the low-altitude economy is expected to grow into a trillion-yuan market and become a lively and promising new force in China's economy.",
        },
        {
            "id": "tr_pred_wukong",
            "badge": "专项预测 · 文化出海热点",
            "title": "《黑神话：悟空》与中华文化“走出去”",
            "chinese": "《黑神话：悟空》（Black Myth: Wukong）以中国四大名著之一《西游记》为背景，利用先进的数字技术，成功展现了古建筑、服饰等中国传统文化元素的独特魅力。游戏中东方美学和丰富中国神话故事深度融合，传递着中华民族的文化传统与情怀，既满足了国内玩家对于文化认同的心理需求，也迎合了全球对中华文化的好奇与向往。《黑神话：悟空》在全球爆火不仅是中国游戏行业的荣耀，更是讲好中国故事、推动中华文化“走出去”的成功典范。",
            "keywords": [
                {"cn": "以……为背景", "en": "be set against the backdrop of"},
                {"cn": "中国四大名著", "en": "the Four Great Classical Novels of China"},
                {"cn": "东方美学", "en": "Eastern aesthetics"},
                {"cn": "文化认同", "en": "cultural identity"},
                {"cn": "讲好中国故事", "en": "tell China's stories well"},
                {"cn": "推动中华文化走出去", "en": "promote Chinese culture globally"},
            ],
            "sentenceHints": [
                "句1：is set against the backdrop of Journey to the West... + By utilizing advanced digital technologies...",
                "句2：用 which not only meets... but also caters to... 衔接国内与全球两层意义。",
                "句3：用 The global popularity / viral success of... 作主语 + not only ... but also ...。",
            ],
            "refHigh": "Black Myth: Wukong is set against the backdrop of Journey to the West, one of the Four Great Classical Novels of China. By utilizing advanced digital technologies, it has successfully demonstrated the unique charm of traditional Chinese cultural elements such as ancient architecture and costumes. In the game, the profound integration of Eastern aesthetics and rich Chinese mythological stories conveys the cultural traditions and sentiments of the Chinese nation, which not only meets the psychological need for cultural identity of domestic players but also caters to the global curiosity about and yearning for Chinese culture. The global popularity of Black Myth: Wukong is not only a pride for China's gaming industry, but also a successful model of telling China's stories well and helping Chinese culture go global.",
            "refBasic": "Black Myth: Wukong is based on Journey to the West, one of China's Four Great Classical Novels. Using advanced digital technology, it successfully shows the unique charm of traditional Chinese culture such as ancient buildings and clothing. In the game, Eastern beauty and rich Chinese myths are deeply combined to pass on Chinese cultural traditions. It not only satisfies Chinese players' need for cultural identity, but also meets the world's curiosity about Chinese culture. The worldwide hit of Black Myth: Wukong is not only an honor for China's game industry, but also a great example of sharing Chinese stories and spreading Chinese culture to the world.",
        },
    ]
    data["writingTranslation"]["translationTasks"] = new_trans + data["writingTranslation"]["translationTasks"]

    # 3. Prepend 3 latest 2025.12 Set 1 Listening drills (Conv1, Pass1, Rec1)
    new_listening = [
        {
            "id": "ls_2025_12_conv1",
            "section": "Section A · 长对话",
            "badge": "🔥 最新 2025年12月 第1套 · Conversation 1",
            "title": "专访资深外交官：如何开启外交职业生涯（4 题）",
            "voicesNote": "男女英美混搭：女主持 US Aria · 男外交官 UK Ryan",
            "script": [
                {"speaker": "W", "voice": "en-US-AriaNeural", "en": "Today's special guest is Lord Blackwell, one of our country's most experienced and distinguished career diplomats. Welcome!", "cn": "女：今天的特邀嘉宾是布莱克韦尔勋爵，我国资历最深、最杰出的职业外交官之一。欢迎您！", "qRef": 1},
                {"speaker": "M", "voice": "en-GB-RyanNeural", "en": "It's my pleasure.", "cn": "男：荣幸之至。"},
                {"speaker": "W", "voice": "en-US-AriaNeural", "en": "Our audience will be most interested in learning about a career in the foreign service. However, before we talk about that, I'd like to ask you about the current developments hitting the news today, regarding the Republic of Winopia. What can you tell us?", "cn": "女：听众对外交工作很感兴趣，不过在此之前，我想问问今天新闻热点中维诺比亚共和国的最新局势。"},
                {"speaker": "M", "voice": "en-GB-RyanNeural", "en": "I'm afraid I don't know much beyond what we've all seen on the news. It looks like the government of Winopia seems to be undergoing some sort of crisis of legitimacy, and an interim administration has been transitionally established until a head of state is agreed on.", "cn": "男：恐怕我也只知道新闻报道的内容。维诺比亚政府似乎正在经历某种合法性危机，目前成立了过渡政府。", "qRef": 2},
                {"speaker": "M", "voice": "en-GB-RyanNeural", "en": "But my career work has mostly focused around the continental spheres of Europe and the Americas, and thus I've never been involved with Winopian relations.", "cn": "男：但我的职业生涯主要集中在欧洲和美洲事务，从未参与过对维关系。"},
                {"speaker": "W", "voice": "en-US-AriaNeural", "en": "Oh, I see. So how does one get a career in foreign relations?", "cn": "女：我明白了。那么一个人该如何开启外交职业生涯呢？"},
                {"speaker": "M", "voice": "en-GB-RyanNeural", "en": "There are many different paths one can take. All diplomats have their own story. In my case, I got a degree in electrical engineering, followed by six years' service in the Air Force. Then I went to law school and upon obtaining a degree in international law, I joined the diplomatic corps where I've been for 22 years.", "cn": "男：有很多不同的路径可选，每位外交官都有自己的故事。我先拿了电气工程学位、空军服役六年，再读国际法，之后在外交界工作了 22 年。", "qRef": 3},
                {"speaker": "W", "voice": "en-US-AriaNeural", "en": "What would you say are the key skills one needs for the job?", "cn": "女：您认为这份工作最需要哪些核心技能？", "qRef": 4},
                {"speaker": "M", "voice": "en-GB-RyanNeural", "en": "There are so many. Being a hard worker and good student is important; you never stop learning. In addition, a diplomat needs to be very articulate in their discourse and rhetoric. Whether it is diffusing tension or enacting policy, people and communication skills are vital.", "cn": "男：很多。勤奋好学很重要；此外外交官必须言辞清晰流畅，无论化解紧张还是推行政策，人际与沟通能力都至关重要。", "qRef": 4},
            ],
            "questions": [
                {
                    "num": 1,
                    "q": "What do we learn about the man from the conversation?",
                    "options": [
                        "He has distinguished himself in foreign service.",
                        "He is his country's ambassador to Winopia.",
                        "He is currently an electrical engineer.",
                        "He craves attention from the media.",
                    ],
                    "answer": 0,
                    "explain": "正式访谈首句直接出题！one of our country's most experienced and distinguished career diplomats → 选 A。C 项混淆过去学历与现职业。",
                },
                {
                    "num": 2,
                    "q": "What does the man say the government of Winopia is probably undergoing?",
                    "options": [
                        "A government reshuffle.",
                        "A fundamental reform.",
                        "Some sort of political reorientation.",
                        "Some sort of crisis of legitimacy.",
                    ],
                    "answer": 3,
                    "explain": "原词视听一致秒选！undergoing some sort of crisis of legitimacy → 选 D。",
                },
                {
                    "num": 3,
                    "q": "According to the man, how does one get a career in foreign relations?",
                    "options": [
                        "All diplomats have more or less similar stories to tell.",
                        "It is a prerequisite to get some practice in diplomacy.",
                        "Different people can take different paths.",
                        "It is a must to first obtain a law degree.",
                    ],
                    "answer": 2,
                    "explain": "疑问句后直接出答案：There are many different paths one can take. All diplomats have their own story → 同义改写为 C。",
                },
                {
                    "num": 4,
                    "q": "What do the speakers mainly discuss by the end of the conversation?",
                    "options": [
                        "Key skills required of a diplomat.",
                        "The making of an expert diplomat.",
                        "Diplomatic discourse and rhetoric.",
                        "Contributions by diplomatic envoys.",
                    ],
                    "answer": 0,
                    "explain": "结尾提问 What would you say are the key skills one needs for the job? → 选 A！C 项只是核心技能之一，以偏概全。",
                },
            ],
        },
        {
            "id": "ls_2025_12_pass1",
            "section": "Section B · 听力篇章",
            "badge": "🔥 最新 2025年12月 第1套 · Passage 1",
            "title": "职场管理智慧：面对员工争议，先善意假设（3 题）",
            "voicesNote": "美音男声播报 · US AndrewNeural",
            "script": [
                {"speaker": "P", "voice": "en-US-AndrewNeural", "en": "One thing I've learned in a quarter century of management is that there are ample gray areas in human behavior and that there may not always be clear right-or-wrong solutions to employee disputes.", "cn": "25 年管理生涯让我明白，人类行为存在大量灰色地带，员工纠纷并非总有非黑即白的对错。"},
                {"speaker": "P", "voice": "en-US-AndrewNeural", "en": "When two people have different versions of the same event, it can be hard to know whom to believe.", "cn": "当两个人对同一事件有不同版本的描述时，很难判断该相信谁。", "qRef": 9},
                {"speaker": "P", "voice": "en-US-AndrewNeural", "en": "One such circumstance always comes back to me. It happened years ago and I no longer even recall what the dispute was about, but I definitely recall the resolution.", "cn": "多年前的一件事让我记忆犹新，我已忘了争端内容，但清清楚楚记得解决办法。", "qRef": 10},
                {"speaker": "P", "voice": "en-US-AndrewNeural", "en": "Two talented young executives had vastly different accounts of the same event and we reached a deadlock. The other manager shared a motto: \"When in doubt, assume positive intent.\"", "cn": "两位优秀年轻高管各执一词陷入僵局，另一位经理分享了名言：“心存疑虑时，先做善意假设。”"},
                {"speaker": "P", "voice": "en-US-AndrewNeural", "en": "We agreed to monitor their actions going forward, but to intervene no further. We assumed the best about both of them and moved on. In fact, their problems didn't recur.", "cn": "我们决定不再进一步干预，往好的方面看待两人并继续推进工作，结果问题再也没复发。", "qRef": 11},
            ],
            "questions": [
                {
                    "num": 9,
                    "q": "When can it be hard to know whom to believe?",
                    "options": [
                        "When two employees propose contrary solutions to their dispute.",
                        "When two employees are directed by their respective manager.",
                        "When two people behave in an apparently clashing manner.",
                        "When two people tell different stories of the same event.",
                    ],
                    "answer": 3,
                    "explain": "原文 different versions of the same event 同义替换为 tell different stories of the same event，选 D。",
                },
                {
                    "num": 10,
                    "q": "What does the speaker definitely recall about the dispute mentioned as an example?",
                    "options": ["How it got resolved.", "How it happened.", "What it was about.", "When it was settled."],
                    "answer": 0,
                    "explain": "转折词 but 后直出答案：but I definitely recall the resolution → 选 A（How it got resolved）。",
                },
                {
                    "num": 11,
                    "q": "What did the speaker and his counterpart do when the two employees gave different accounts of the same event?",
                    "options": [
                        "They intervened promptly lest their dispute escalate.",
                        "They tried to ascertain the actual facts of the matter.",
                        "They assumed the best about them and moved on.",
                        "They persuaded them to put their conflict aside.",
                    ],
                    "answer": 2,
                    "explain": "原句视听一致：We assumed the best about both of them and moved on → 秒选 C！",
                },
            ],
        },
        {
            "id": "ls_2025_12_rec1",
            "section": "Section C · 讲话/报道/讲座 (20% 得分王)",
            "badge": "🔥 最新 2025年12月 第1套 · Recording 1",
            "title": "航空科普：托运行李为何会彻底丢失？（3 题）",
            "voicesNote": "英音女声播报 · UK SoniaNeural",
            "script": [
                {"speaker": "L", "voice": "en-GB-SoniaNeural", "en": "Every year, of the more than 2.5 billion bags checked onto flights worldwide, 26 million go missing, and 1 million never make it back to their original owner.", "cn": "全球每年超过 25 亿件托运行李中，有 2600 万件遗失，其中 100 万件永远找不到主人。"},
                {"speaker": "L", "voice": "en-GB-SoniaNeural", "en": "Bad weather, flight delays, and miscoded destination tags are a few of the reasons. But the number one reason a bag ends up lost is that it has no ID tag and airlines don't know to whom it belongs.", "cn": "恶劣天气和错码标签只是部分原因；行李最终丢失的首要原因是没有身份标签，航司不知归属。", "qRef": 16},
                {"speaker": "L", "voice": "en-GB-SoniaNeural", "en": "Some airports have sophisticated, automated systems, including scanners and sorting machines that route baggage to the appropriate gate. Even so, all that technology may not save your baggage tag from being torn off on the conveyor belt, making you the owner of a bag with no name.", "cn": "部分机场虽有先进自动化分拣系统，但仍难防标签在传送带上被扯掉。", "qRef": 17},
                {"speaker": "L", "voice": "en-GB-SoniaNeural", "en": "It takes about three months to go from missing in action to irretrievably lost, after which bags are donated or sold at auction. So, never pack anything of real value in your checked baggage, and make sure your name and phone number are on the bag.", "cn": "行李三个月找不回就会被捐赠或拍卖；因此切勿在托运行李中放贵重物品，务必标上姓名和电话。", "qRef": 18},
            ],
            "questions": [
                {
                    "num": 16,
                    "q": "What is the number one reason a bag ends up lost according to this talk?",
                    "options": [
                        "Its owner's flight is delayed because of bad weather.",
                        "Airlines cannot find its owner without an ID tag on it.",
                        "Airline staff have not correctly coded its destination tag.",
                        "Its owner has forgot to pick it up from the baggage claim.",
                    ],
                    "answer": 1,
                    "explain": "转折词 + 序数词信号词 But the number one reason 直接定位！has no ID tag and airlines don't know to whom it belongs → 选 B。",
                },
                {
                    "num": 17,
                    "q": "What may happen to your baggage even when there are sophisticated, automated systems?",
                    "options": [
                        "Its tag may get torn off on the conveyor belt.",
                        "Its tag may get stuck in the sorting machine.",
                        "It may be sent to a wrong destination.",
                        "It may be picked up by someone else.",
                    ],
                    "answer": 0,
                    "explain": "转折信号词 Even so 后原词复现：save your baggage tag from being torn off on the conveyor belt → 秒选 A。",
                },
                {
                    "num": 18,
                    "q": "What does the speaker advise us to do at the end of the talk?",
                    "options": [
                        "Purchase irretrievably lost things at auction.",
                        "Contact the airport staff to find our missing bag.",
                        "Get the airline agent's phone number before boarding.",
                        "Avoid packing valuable items in our checked baggage.",
                    ],
                    "answer": 3,
                    "explain": "结尾总结词 So 后直出建议：never pack anything of real value in your checked baggage → 选 D！",
                },
            ],
        },
    ]
    data["listening"]["drills"] = new_listening + data["listening"]["drills"]

    # 4. Prepend 2025.12 Set 1 Careful Reading Passage 1
    new_cr = [
        {
            "id": "cr_2025_12_1",
            "badge": "🔥 最新真题 · 2025年12月 第1套 · 仔细阅读",
            "title": "Losing Friends on the Road to Success（追求成功与极端个人主义）",
            "recommendedMin": 9,
            "paragraphs": [
                {"id": "p1", "text": "Many see friendships as a comfort blanket: a shoulder to cry on, a reliable soul to confide in. However, more often than not, in our eagerness to seek individual success, we lose friends along the way and that has become part of the process.", "qRef": 46},
                {"id": "p2", "text": "The chaos and never-ending turmoil that accompanies everyday life is an aggressive obstacle in the pursuit of stable friendships. As students, we use this excuse to shrug off losing people who we once thought to be loved ones."},
                {"id": "p3", "text": "Instead of viewing our lives as a race, where everyone is on their own path to some form of success, we must relearn to value the connections we make along the track. We must reevaluate the harm of radical, individual freedom.", "qRef": 47},
                {"id": "p4", "text": "Radical individualism elevates the freedom of the individual over the collective. It argues, for instance, that universal healthcare, an example of collectivism, threatened the dream of many Americans."},
                {"id": "p5", "text": "Many of us have fallen victim to an individualistic culture. Society tends to celebrate personal achievement and commend it based on the assumption that winning or succeeding is a consequence of working harder than the next person.", "qRef": 48},
                {"id": "p6", "text": "As a society, we idolize the concept of \"losing friends on the road to success.\" It's preached in many success stories, and it's embedded in the way we see growth. Motivational speakers will push their audience to be complacent to the inevitable end of losing friends. Spend too much time with friends? You're losing time better utilized on your achievements. Invest time in your relationships? Invest time in your work instead.", "qRef": 49},
                {"id": "p7", "text": "This constant need to succeed has blinded us from seeing through the whirlwind of change that accompanies our everyday lives. We are expected to tangibly succeed, earn awards, get higher positions, earn better grades. In order to succeed, we lose friends, and that has sadly become normalized."},
                {"id": "p8", "text": "We cannot be complacent with losing friendships because they are our anchors. Yes, pursue success, challenge yourself, push limits. But contrary to all the self-proclaimed success experts, doing it alone does not make you more successful or any better than someone who achieved it with the help of others.", "qRef": 50},
                {"id": "p9", "text": "Put effort into fostering healthy relationships, and maintaining them through your busy schedule that seems like it leaves no time for anyone else. Although we may be living in a society that treasures the independent pursuit of achievement, having people to support and love you on the way is far more important than any end result."},
            ],
            "questions": [
                {
                    "num": 46,
                    "q": "What often happens when people are eager to pursue individual success?",
                    "options": ["They lack a shoulder to cry on.", "They have no soul to confide in.", "They cannot find reliable friends.", "They ignore their ties with friends."],
                    "answer": 3,
                    "paraRef": "p1",
                    "explain": "【定位】第 1 段第 2 句：in our eagerness to seek individual success, we lose friends along the way → 同义概括为 D（忽视与朋友的联系）。",
                },
                {
                    "num": 47,
                    "q": "What does the author advise people to do in their pursuit of radical individualism?",
                    "options": ["Reexamine its detrimental effects.", "Shrug off the loss of their loved ones.", "Avoid the chaos and turmoil involved.", "Remove aggressive obstacles in the way."],
                    "answer": 0,
                    "paraRef": "p3",
                    "explain": "【定位】第 3 段尾句：We must reevaluate the harm of radical, individual freedom → reevaluate 对应 reexamine，harm 对应 detrimental effects，选 A！",
                },
                {
                    "num": 48,
                    "q": "What is American society's assumption of personal achievement?",
                    "options": ["It is to be duly celebrated and highly commended.", "It is a sure way to fulfill a person's dream.", "It revolves around an individualistic culture.", "It reflects a person's exceptional endeavor."],
                    "answer": 3,
                    "paraRef": "p5",
                    "explain": "【定位】第 5 段 assumption 后的同位语从句：winning or succeeding is a consequence of working harder than the next person → 同义改写为 D（exceptional endeavor 非凡努力）。",
                },
                {
                    "num": 49,
                    "q": "What is preached in many success stories?",
                    "options": [
                        "Attaching importance to academic gains on the road to success.",
                        "Investing one's time in work instead of connecting with friends.",
                        "Trying to strengthen friendships in one's pursuit of personal success.",
                        "Excelling in academic performance to get into a prestigious college.",
                    ],
                    "answer": 1,
                    "paraRef": "p6",
                    "explain": "【定位】第 6 段尾句：Invest time in your relationships? Invest time in your work instead → 选 B。",
                },
                {
                    "num": 50,
                    "q": "What can we infer from the passage regarding the pursuit of success?",
                    "options": [
                        "No one can succeed without pushing limits.",
                        "No one can afford to neglect close friends.",
                        "Collectivism is superior to individualism.",
                        "Success experts often lead people to ruin.",
                    ],
                    "answer": 1,
                    "paraRef": "p8",
                    "explain": "【定位】第 8–9 段主旨收尾：We cannot be complacent with losing friendships because they are our anchors... having people to support and love you is far more important → 合理推论选 B！",
                },
            ],
        }
    ]
    data["reading"]["carefulReadingDrills"] = new_cr + data["reading"]["carefulReadingDrills"]

    # 5. Prepend 2025.12 Set 1 Banked Cloze
    new_bc = [
        {
            "id": "bc_2025_12_1",
            "badge": "🔥 最新真题 · 2025年12月 第1套 · 选词填空",
            "title": "Is It Ever Too Late to Start Exercising?（40岁开始锻炼晚吗？ · 10 空）",
            "segments": [
                "By now, it is generally accepted that regular exercise comes with an assortment of health benefits for people who maintain the habit over time. But is it ",
                {"blank": 26},
                " too late to start?\n\nNew research looked at people who increased their exercise levels after their 40s beyond levels they had when they were younger and those individuals showed declines in their risk of early ",
                {"blank": 27},
                ", which were similar to those of people who exercised consistently throughout their lives. This was a ",
                {"blank": 28},
                " of 32% to 35% compared to people who did not exercise. Those who began exercising in middle age also saw reductions in their incidence of ",
                {"blank": 29},
                " diseases, such as heart disease and cancer, which were similar to the steady exercisers.\n\nSo why bother exercising consistently throughout your life? The authors of the study ",
                {"blank": 30},
                " that some might interpret the study's findings to mean that they can delay starting an exercise program, but this would be a mistake. There are other benefits, both mental and physical, to staying consistently active that we should not ",
                {"blank": 31},
                ". These real health benefits include better ",
                {"blank": 32},
                " functioning and lowered risk of gaining weight. The latter is ",
                {"blank": 33},
                " important given the global obesity epidemic. In addition, experts assert that starting younger is better because, if you make a habit of exercising when you are young, you are more likely to keep up those ",
                {"blank": 34},
                " later in life. It is ideal, then, for people to start exercising when they are children or ",
                {"blank": 35},
                ", and it is good to maintain an active lifestyle at all times regardless of your age. However, this study does indicate that, if you have not been active, you can still benefit if you start becoming active in your 40s and 50s.",
            ],
            "bank": [
                {"key": "A", "word": "adolescents", "pos": "n.复", "cn": "青少年"},
                {"key": "B", "word": "arbitrarily", "pos": "adv.", "cn": "随意地，武断地"},
                {"key": "C", "word": "chronic", "pos": "adj.", "cn": "慢性的，长期的"},
                {"key": "D", "word": "cognitive", "pos": "adj.", "cn": "认知的"},
                {"key": "E", "word": "concede", "pos": "v.原形", "cn": "承认"},
                {"key": "F", "word": "disregard", "pos": "v.原形", "cn": "忽视，不顾"},
                {"key": "G", "word": "drop", "pos": "n. / v.原形", "cn": "下降，减少"},
                {"key": "H", "word": "ever", "pos": "adv.", "cn": "在任何时候，从来"},
                {"key": "I", "word": "maneuver", "pos": "n. / v.原形", "cn": "策略，演习"},
                {"key": "J", "word": "mortality", "pos": "n.", "cn": "死亡，死亡率"},
                {"key": "K", "word": "particularly", "pos": "adv.", "cn": "尤其，特别"},
                {"key": "L", "word": "patterns", "pos": "n.复", "cn": "模式，习惯方式"},
                {"key": "M", "word": "refute", "pos": "v.原形", "cn": "反驳，驳斥"},
                {"key": "N", "word": "stereotype", "pos": "n.", "cn": "刻板印象"},
                {"key": "O", "word": "vocal", "pos": "adj.", "cn": "嗓音的，发声的"},
            ],
            "answers": {
                "26": {"key": "H", "explain": "is it + 副词 + too late；意为“开始锻炼是否在任何时候都不晚？”，选 H ever。"},
                "27": {"key": "J", "explain": "risk of early + 名词；early mortality 固定搭配“过早死亡”，选 J。"},
                "28": {"key": "G", "explain": "a + 单数名词 + of 32% to 35%；承接前句 declines，意为“下降幅度”，选 G drop。"},
                "29": {"key": "C", "explain": "形容词 + diseases（后举心脏病、癌症为例）；慢性疾病 chronic diseases，选 C。"},
                "30": {"key": "E", "explain": "主语复数 The authors 后缺动词原形谓语；作者“承认”有人可能误解结果，选 E concede。"},
                "31": {"key": "F", "explain": "should not + 动词原形；不应“忽视”这些身心益处，选 F disregard。"},
                "32": {"key": "D", "explain": "better + 形容词 + functioning；高频搭配 cognitive functioning（认知功能），选 D。"},
                "33": {"key": "K", "explain": "is + 副词 + important；鉴于全球肥胖流行，后者“尤为”重要，选 K particularly。"},
                "34": {"key": "L", "explain": "those + 复数名词；更容易在日后保持这些锻炼“模式”，选 L patterns。"},
                "35": {"key": "A", "explain": "children or + 复数名词（与 children 并列人群）；儿童或“青少年”，选 A adolescents。"},
            },
            "translation": "人们普遍认为规律锻炼有益健康，但开始锻炼是否永远都不晚？新研究表明，40多岁后才增加锻炼量的人，其早逝风险下降 32%–35%，患心脏病和癌症等慢性病的概率也显著降低，效果接近终身锻炼者。不过作者承认这并非推迟锻炼的借口，因为持续活跃还能改善认知功能、降低肥胖风险；理想做法是从儿童或青少年期养成习惯。",
        }
    ]
    data["reading"]["bankedClozeDrills"] = new_bc + data["reading"]["bankedClozeDrills"]

    # 6. BRAND-NEW Long Reading Matching Drill (Section B, 10% = 71 pts) from 2025.12 Set 1!
    data["reading"]["longReadingDrills"] = [
        {
            "id": "lr_2025_12_1",
            "badge": "🔥 最新真题 · 2025年12月 第1套 · 长篇阅读段落匹配 (10%)",
            "title": "Restaurants are now employing robots—should chefs be worried?（16 段 · 10 题）",
            "recommendedMin": 15,
            "paragraphs": [
                {"letter": "A", "text": "Like most chefs, Flippy is not afraid of hard work. Since last summer, that has meant 11 am until 7 pm shifts at Caliburger in Pasadena, California, as well as short assignments at Chick-N-Tots at Dodger Stadium in Los Angeles. These are long hours of repetitive work, where the boss demands absolute consistency. But you won't hear Flippy complain or say anything, in fact. For Flippy is a robot—a cloud-connected mechanical arm with 3D thermal scanners for eyes—that can flip burgers or fry 80 baskets of food an hour, monitor that food and even clean up afterwards."},
                {"letter": "B", "text": "Flippy was created by Miso Robotics, part of the Cali Group, which is described by its CEO, John Miller, as: \"A technology company that happens to sell cheeseburgers.\" Cali creates new machines that it road-tests in its Caliburger restaurants across the world, into which Flippy will be deployed this year. Also in California, Bear Robotics has developed a self-guiding robot, Penny, which has so far served 40,000 diners."},
                {"letter": "C", "text": "Ten years ago, robot-chefs and waiters were pure science fiction. Today, they are a reality, and at prices that make them a plausible investment. From May, Penny will be shipped on a subscription basis that offers \"an immediate return\", says Bear Robotics' chief operating officer, Juan Higueros. Flippy will cost a reported $60,000 to $100,000. Fully automated burger restaurants managed with minimal human oversight—where customers order at screens, pay electronically and eat food cooked and delivered by robots—are now a possibility."},
                {"letter": "D", "text": "The technology exists, it just needs knitting together cost-effectively and in a way diners buy into. In an industry keen to slash labour costs and increase profits, further automation seems inevitable. After an eight-month test at Kang Nam Tofu House in California, Bear Robotics credited Penny with driving a 28% increase in sales. Meanwhile, in US trials, the self-ordering screens that McDonald's is currently installing at its 1,300 UK restaurants yielded a reported 30% rise in order values."},
                {"letter": "E", "text": "Personalisation is seen as key to the appeal of this technology, alongside its ability to reliably push so-called \"upsells\" (meal deals, extras, larger drinks) to customers. Soon when you log into a restaurant app, it will be able to use your data and purchasing history to recommend dishes to you—factoring in everything from the weather to your mood."},
                {"letter": "F", "text": "\"Right now people compromise on choice. We're presented with a one-size-fits-all menu. Ultimately, technology can allow us to make personal choices,\" says Tom Weaver, CEO at the hospitality tech company Flyt. He talks enthusiastically about the Helsinki pop-up Take-In, where diners ordered dishes from various delivery services. \"For the first time in a few hundred years, digital is allowing us to create new versions of restaurants.\""},
                {"letter": "G", "text": "If high-street fast food is automation-ready, its impact on high-end restaurants is likely to be subtler and slower. \"It'll probably be a very long time before we see a five-star robot-chef,\" says Noel Sharkey, professor of AI and robotics at the University of Sheffield. \"Apart from the AI creativity gap, great cooking involves a subtle understanding of ingredients and delicate cooking that would be enormously challenging for robots.\""},
                {"letter": "H", "text": "Currently, robots have limited functionality. A human needs to load Penny with plates that diners lift off themselves. At the robot-powered US pizza-delivery company Zume, the more difficult jobs, such as topping pizzas, are still done by humans. But Moley, which will launch soon, offers an idea of the sophistication to come—its robotic arms are fixed over a stove and programmed to prepare dishes from raw ingredients."},
                {"letter": "I", "text": "For now, the kitchen technology that QSR Automations supplies to Mitchells & Butlers' pubs or KFC is less glamorous. Rather than having a chef shouting out diners' orders, the QSR system automatically distributes those orders across screens so that your plate of fish, chips and peas comes together at the right time."},
                {"letter": "J", "text": "The restaurant industry is currently suffering a severe shortage of skilled chefs—a deficit of 11,000, according to the skills agency People 1st. \"Automation systems designed to make the process more idiot-proof are trying to bridge that gap,\" says Stefan Chomka, the editor of Restaurant magazine."},
                {"letter": "K", "text": "In terms of simplifying or enhancing the customer experience, online restaurant booking has been the easily-won success of the internet age. Automated at-table ordering and payment is seen as the next landmark. Until then, early adopters may well experience growing but \"lower than expected\" acceptance."},
                {"letter": "L", "text": "Embarrassing failures in restaurant tech frequently hit the headlines: the TGI Fridays drone that injured a photographer; US burger chain Shake Shack having to retreat from plans for entirely cashless ordering sites. But, says Chomka, such technology could miss the mark if it only offers \"solutions to problems that don't really exist\"."},
                {"letter": "M", "text": "That attachment to the human art of hospitality will be heartening for staff who see automation as a threat to jobs. \"Unite is concerned that without safeguards, any benefits will bypass workers in low-paying jobs, such as waiters,\" says the union's London regional officer, Dave Turnbull."},
                {"letter": "N", "text": "The industry principle is that automation will allow it to redeploy staff more effectively. Jobs will change, if not immediately decrease in number. \"Self-order screens mean more demand for people front-of-house. Last year, we recruited 1,000 new managers,\" says McDonald's COO, Jason Clark."},
                {"letter": "O", "text": "But ultimately the chance to reduce overheads by employing fewer people or at lower rates will be what attracts big brands to technology. Invariably, over the next 10 years, jobs will go in conventional bricks-built restaurants, not least because automation will boost their rapidly growing rival: delivery. Companies such as Domino and Just Eat have experimented with robot and drone delivery."},
                {"letter": "P", "text": "Combined with machine learning of anticipated order volumes and minute-by-minute cooking data, that robot fleet could deliver almost instantly. \"Restaurants will prepare food ahead of orders coming in,\" predicts Just Eat's director of engineering, Daniel Richardson. In the dining room and on your doorstep, the robots are coming."},
            ],
            "statements": [
                {"num": 36, "text": "It is now possible to fully automate a burger restaurant with little human supervision.", "answer": "C", "explain": "定位词 fully automate a burger restaurant / little human supervision 对应 C 段尾句 Fully automated burger restaurants managed with minimal human oversight... are now a possibility。"},
                {"num": 37, "text": "At a robot-powered US company, complicated tasks still have to be performed by humans.", "answer": "H", "explain": "定位词 robot-powered US company 锁定 H 段 Zume：the more difficult jobs, such as topping pizzas, are still done by humans。"},
                {"num": 38, "text": "More automation appears to be a certainty in industries eager to cut labour costs and raise profits.", "answer": "D", "explain": "对应 D 段第 2 句：In an industry keen to slash labour costs and increase profits, further automation seems inevitable。"},
                {"num": 39, "text": "There are often front-page reports of failures in technological innovation of the restaurant industry.", "answer": "L", "explain": "front-page reports 同义替换 L 段首句 frequently hit the headlines（Embarrassing failures in restaurant tech）。"},
                {"num": 40, "text": "Robot-chef Flippy does not fear laborious work, nor does it make any complaints.", "answer": "A", "explain": "专有名词 Flippy 锁定 A 段：not afraid of hard work + won't hear Flippy complain。"},
                {"num": 41, "text": "Digital technology makes it possible for businesses to innovate restaurant models.", "answer": "F", "explain": "对应 F 段尾句：digital is allowing us to create new versions of restaurants。"},
                {"num": 42, "text": "Fondness for human warmth in catering to customers will give hope to employees who are afraid of losing jobs to robots.", "answer": "M", "explain": "对应 M 段首句：attachment to the human art of hospitality will be heartening for staff who see automation as a threat to jobs。"},
                {"num": 43, "text": "There is an acute shortage of experienced chefs in the catering industry and automated cooking is expected to fill the gap.", "answer": "J", "explain": "对应 J 段：severe shortage of skilled chefs + Automation systems... are trying to bridge that gap。"},
                {"num": 44, "text": "Over the coming decade, many jobs in traditional restaurants will disappear due to robot delivery.", "answer": "O", "explain": "时间词 Over the coming decade 对应 O 段 over the next 10 years，jobs will go in conventional bricks-built restaurants... delivery。"},
                {"num": 45, "text": "According to an expert in AI and robotics, it may be quite some time before a master robot-chef appears.", "answer": "G", "explain": "专有概念 AI and robotics 锁定 G 段诺埃尔·夏基教授：It'll probably be a very long time before we see a five-star robot-chef。"},
            ],
        }
    ]

    # Validate
    for bc in data["reading"]["bankedClozeDrills"]:
        blanks = [str(s["blank"]) for s in bc["segments"] if isinstance(s, dict)]
        assert len(blanks) == 10, f"Bad blank count in {bc['id']}"
    for lr in data["reading"]["longReadingDrills"]:
        letters = {p["letter"] for p in lr["paragraphs"]}
        assert len(lr["statements"]) == 10
        for st in lr["statements"]:
            assert st["answer"] in letters

    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Upgraded {OUT} ({OUT.stat().st_size:,} bytes): "
        f"writing={len(data['writingTranslation']['writingPrompts'])}, "
        f"trans={len(data['writingTranslation']['translationTasks'])}, "
        f"listen={len(data['listening']['drills'])}, "
        f"careful={len(data['reading']['carefulReadingDrills'])}, "
        f"longRead={len(data['reading']['longReadingDrills'])}, "
        f"cloze={len(data['reading']['bankedClozeDrills'])}"
    )


if __name__ == "__main__":
    upgrade()
