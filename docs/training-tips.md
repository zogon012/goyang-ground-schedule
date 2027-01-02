# 훈련 도움말

아이와 둘이 구장에 가서 훈련할 때 쓸 정보를 `static/tips.json`에 모았다. 화면은 지금 날씨에 맞는 묶음에서 골라 보여 준다.

## 고르는 기준

- 하늘 상태는 날씨 코드, 강수 확률, 강수량으로 나누고 추위와 더위는 체감온도로 나눈다.
- 번개, 눈, 체감 영하 18도 이하면 실내 훈련만 보여 준다.
- 비, 안개, 체감 영하 9도 이하, 체감 30도 이상이면 달리기와 1대1처럼 미끄럽거나 무리가 가는 훈련을 뺀다.
- 한 번 나온 것은 그 상황의 목록을 다 볼 때까지 다시 나오지 않는다. 본 기록은 브라우저에만 둔다.

상황과 묶음을 잇는 표는 `static/index.html`의 `SKY_TIPS`, `TEMPERATURE_TIPS`, `LIMITED_TRAINING`에 있다. 묶음을 더하거나 지우면 이 표도 함께 고친다. 어긋나면 `tests/test_tips.py`가 실패한다.

## 글 규칙

- 훈련에 바로 쓸 정보만 넣는다. 농담과 응원 문구는 넣지 않는다.
- 날씨 묶음은 24자, 나머지는 38자까지. 중학교 1학년이 바로 알 수 있는 말로 쓴다.
- 훈련은 거리와 횟수를 적고, 어른과 아이 둘이 공 한두 개와 콘으로 할 수 있는 것을 고른다.
- 몸과 안전에 관한 내용은 아래 자료에서 확인한 것만 쓴다.

## 근거 자료

| 내용 | 자료 |
|------|------|
| 더위, 추위, 번개, 선크림 | [미국축구협회 환경 지침](https://r2rsoccer.squarespace.com/environmental) |
| 체감 33도 | [기상청 폭염특보 안내](https://www.weather.go.kr/w/resources/pdf/heat_wave_night_brochure.pdf) |
| 추위 단계별 체감온도 | [전미선수트레이너협회](https://pmc.ncbi.nlm.nih.gov/articles/PMC2582557) |
| 온열질환, 한랭질환 | 질병관리청 [온열](https://www.kdca.go.kr/bbs/kdca/42/215368/artclView.do), [한랭](https://www.kdca.go.kr/bbs/kdca/42/309528/artclView.do) |
| 물 마시는 양, 에너지 음료 | 미국소아과학회 [더위와 물](https://ghhin.org/wp-content/uploads/zpe0091100e741.pdf), [음료](https://pubmed.ncbi.nlm.nih.gov/21624882/) |
| 몸 풀기 | 국제축구연맹 [FIFA 11+ for Kids](https://tcomn.com/wp-content/uploads/2024/08/FIFA-11-Football.pdf), [FIFA 11+](https://www.wakemed.org/sites/default/files/pdf/Ortho/fifa%20basic%20warm%20up%20exercises.pdf) |
| 훈련 시간 | [미국유소년축구협회](https://www.ohtsl.com/coaching/file285.pdf) |
| 헤딩 횟수 | [잉글랜드축구협회](https://www.thefa.com/-/media/cfa/norfolkfa/files/news/fa-docs/heading-guidance/youth-heading-guidance-updated-july-2021.ashx) |
| 공 크기, 공기압 | [대한축구협회](https://img.kfa.or.kr/data_rule/youth_rule_2025_02.pdf), [국제축구평의회](https://www.theifab.com/laws/latest/the-ball/) |
| 스로인, 골킥, 오프사이드, 골키퍼 8초 | 2026/27 경기 규칙 [15조](https://www.thefa.com/-/media/files/thefaportal/governance-docs/laws-of-the-game/2026-27/law-15---the-throw-in.ashx), [16조](https://www.thefa.com/-/media/files/thefaportal/governance-docs/laws-of-the-game/2026-27/law-16---the-goal-kick.ashx), [11조](https://www.thefa.com/-/media/files/thefaportal/governance-docs/laws-of-the-game/2026-27/law-11---offside.ashx), [12조](https://www.thefa.com/-/media/files/thefaportal/governance-docs/laws-of-the-game/2026-27/law-12---fouls-and-misconduct.ashx) |
| 잠, 쉬는 날 | [수면 권장 시간](https://pubmed.ncbi.nlm.nih.gov/27250809/), [수면과 부상](https://pubmed.ncbi.nlm.nih.gov/25028798/), [과사용 부상 예방](https://www.healthychildren.org/English/health-issues/injuries-emergencies/sports-injuries/pages/preventing-overuse-injuries.aspx) |
| 늘리기, 준비운동 | [늘리기](https://www.nationwidechildrens.org/specialties/sports-medicine/sports-medicine-articles/stretching), [준비운동](https://connecticutchildrens.org/growing-healthy/there-best-way-young-athletes-warm-sports) |
| 머리, 이, 허리, 발목, 코피 | [뇌진탕](https://www.cdc.gov/heads-up/response/index.html), [빠진 이](https://www.healthychildren.org/English/health-issues/injuries-emergencies/Pages/First-Aid-for-a-Knocked-Out-Permanent-Tooth.aspx), [허리](https://www.nationwidechildrens.org/specialties/sports-medicine/sports-medicine-articles/low-back-pain-could-it-be-a-spondy), [발목](https://www.chkd.org/patient-family-resources/our-blog/does-my-child-need-an-ankle-x-ray/), [코피](https://www.msdmanuals.com/ko/home/이비인후과-장애/코-및-인후-장애-증상/코피) |
| 성장기 부상, 인조잔디 온도 | [키가 크는 때의 축구 부상](https://pubmed.ncbi.nlm.nih.gov/24022568/), [인조잔디](https://koreascience.kr/article/JAKO201919341608692.page) |
