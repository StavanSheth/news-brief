# News Brief: sources and environment

Everything below is free and needs no API key. Regenerate with `python scripts/make_sources_doc.py`.

## Collectors

| Collector | Script | What it gets | Past dates? | Limits |
|---|---|---|---|---|
| RSS feeds | `scripts/fetch_news.py` | Full articles from the feeds below | Only what the feed still lists (1-4 days) | 25 items per feed per run |
| GDELT archive | `scripts/fetch_gdelt.py` | Worldwide news search with original links and source country | Yes (months back) | 1 request per 5-6 s; often rate-limited |
| Google News search | `scripts/fetch_extra.py` (gnews) | Headline, outlet and date per topic and per country, with `after:`/`before:` dates | Yes | Links go via news.google.com; no article text |
| Wikipedia Current events | `scripts/fetch_extra.py` (wiki) | Curated daily world events with source links (geopolitics, policy, economy) | Yes | One page per day |
| Hacker News | `scripts/fetch_extra.py` (hn) | Top tech stories of the day (60+ points) | Yes | Titles only |
| YouTube | `scripts/fetch_youtube.py` | New videos from the channels below, with transcripts | Latest ~15 per channel | Transcripts may be blocked from cloud servers |
| Web search gap fill | `/news-brief` skill (Claude) | 1-2 searches for thin P0 domains | Yes | Uses Claude usage |

## RSS feeds (62 working of 70)

| Source | Tier | Domains | Status | Feed |
|---|---|---|---|---|
| BBC World | 2 | geopolitics, government-policy | on | https://feeds.bbci.co.uk/news/world/rss.xml |
| BBC Technology | 2 | technology-companies | on | https://feeds.bbci.co.uk/news/technology/rss.xml |
| BBC Business | 2 | finance, energy | on | https://feeds.bbci.co.uk/news/business/rss.xml |
| The Guardian World | 2 | geopolitics | on | https://www.theguardian.com/world/rss |
| The Guardian Technology | 2 | technology-companies | on | https://www.theguardian.com/uk/technology/rss |
| Al Jazeera | 2 | geopolitics | on | https://www.aljazeera.com/xml/rss/all.xml |
| Deutsche Welle | 2 | geopolitics | on | https://rss.dw.com/rdf/rss-en-all |
| NPR News | 2 | government-policy | on | https://feeds.npr.org/1001/rss.xml |
| CNBC Top News | 2 | finance, technology-companies | on | https://www.cnbc.com/id/100003114/device/rss/rss.html |
| TechCrunch | 2 | startups-venture-capital, technology-companies, artificial-intelligence | on | https://techcrunch.com/feed/ |
| The Verge | 2 | technology-companies | on | https://www.theverge.com/rss/index.xml |
| Ars Technica | 2 | technology-companies, space, cybersecurity | on | https://feeds.arstechnica.com/arstechnica/index |
| Wired | 2 | technology-companies | on | https://www.wired.com/feed/rss |
| MIT Technology Review | 2 | artificial-intelligence, research | on | https://www.technologyreview.com/feed/ |
| VentureBeat AI | 3 | artificial-intelligence | on | https://venturebeat.com/category/ai/feed/ |
| OpenAI News | 1 | artificial-intelligence | on | https://openai.com/news/rss.xml |
| Google AI Blog | 1 | artificial-intelligence | on | https://blog.google/technology/ai/rss/ |
| Google DeepMind | 1 | artificial-intelligence, research | on | https://deepmind.google/blog/rss.xml |
| Hugging Face Blog | 1 | artificial-intelligence, github-open-source | on | https://huggingface.co/blog/feed.xml |
| arXiv cs.AI | 1 | research, artificial-intelligence | on | https://rss.arxiv.org/rss/cs.AI |
| arXiv cs.CL | 1 | research, artificial-intelligence | on | https://rss.arxiv.org/rss/cs.CL |
| arXiv quant-ph | 1 | quantum-computing, research | on | https://rss.arxiv.org/rss/quant-ph |
| GitHub Blog | 1 | github-open-source, software-engineering | on | https://github.blog/feed/ |
| InfoQ | 3 | software-engineering | on | https://feed.infoq.com/ |
| Hacker News front page | 3 | software-engineering, github-open-source | on | https://hnrss.org/frontpage |
| LWN.net | 2 | github-open-source | on | https://lwn.net/headlines/rss |
| AWS What's New | 1 | software-engineering | on | https://aws.amazon.com/about-aws/whats-new/recent/feed/ |
| CISA Advisories | 1 | cybersecurity | off (dead) | https://www.cisa.gov/cybersecurity-advisories/all.xml |
| Krebs on Security | 2 | cybersecurity | on | https://krebsonsecurity.com/feed/ |
| BleepingComputer | 2 | cybersecurity | on | https://www.bleepingcomputer.com/feed/ |
| The Hacker News | 3 | cybersecurity | on | https://feeds.feedburner.com/TheHackersNews |
| Dark Reading | 3 | cybersecurity | on | https://www.darkreading.com/rss.xml |
| Semiconductor Engineering | 2 | semiconductor-industry | on | https://semiengineering.com/feed/ |
| Tom's Hardware | 3 | semiconductor-industry | on | https://www.tomshardware.com/feeds/all |
| The Quantum Insider | 3 | quantum-computing | on | https://thequantuminsider.com/feed/ |
| NASA News | 1 | space | on | https://www.nasa.gov/news-release/feed/ |
| SpaceNews | 2 | space | on | https://spacenews.com/feed/ |
| ESA Top News | 1 | space | on | https://www.esa.int/rssfeed/TopNews |
| Defense News | 2 | defence | on | https://www.defensenews.com/arc/outboundfeeds/rss/ |
| Breaking Defense | 2 | defence | on | https://breakingdefense.com/feed/ |
| War on the Rocks | 3 | defence, geopolitics | on | https://warontherocks.com/feed/ |
| IEA News | 1 | energy | off (dead) | https://www.iea.org/api/rss/news |
| Electrek | 3 | energy | on | https://electrek.co/feed/ |
| OilPrice.com | 3 | energy | on | https://oilprice.com/rss/main |
| gCaptain | 2 | shipping-logistics | on | https://gcaptain.com/feed/ |
| FreightWaves | 2 | shipping-logistics | on | https://www.freightwaves.com/news/feed |
| Splash247 | 3 | shipping-logistics | on | https://splash247.com/feed/ |
| IndustryWeek | 3 | manufacturing-industrial-policy | off (dead) | https://www.industryweek.com/rss |
| US Federal Reserve press releases | 1 | finance | on | https://www.federalreserve.gov/feeds/press_all.xml |
| ECB press releases | 1 | finance | on | https://www.ecb.europa.eu/rss/press.html |
| RBI press releases | 1 | finance | on | https://www.rbi.org.in/pressreleases_rss.xml |
| Mint Markets | 2 | finance | on | https://www.livemint.com/rss/markets |
| Economic Times Markets | 2 | finance | on | https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms |
| PIB India | 1 | government-policy, opportunities | on | https://www.pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3 |
| The Hindu National | 2 | government-policy, regional-subnational-government | on | https://www.thehindu.com/news/national/feeder/default.rss |
| The Hindu States | 2 | regional-subnational-government | off (dead) | https://www.thehindu.com/news/national/states/feeder/default.rss |
| Indian Express India | 2 | government-policy, regional-subnational-government | on | https://indianexpress.com/section/india/feed/ |
| ThePrint | 2 | government-policy, geopolitics | off (dead) | https://theprint.in/feed/ |
| Inc42 | 3 | startups-venture-capital | on | https://inc42.com/feed/ |
| ET Tech | 2 | technology-companies, startups-venture-capital | on | https://economictimes.indiatimes.com/tech/rssfeeds/13357270.cms |
| European Commission press | 1 | government-policy | on | https://ec.europa.eu/commission/presscorner/api/rss?language=en |
| Politico Europe | 2 | government-policy, geopolitics | on | https://www.politico.eu/feed/ |
| Y Combinator Blog | 1 | startups-venture-capital | on | https://www.ycombinator.com/blog/rss/ |
| Crunchbase News | 2 | startups-venture-capital | on | https://news.crunchbase.com/feed/ |
| Devpost hackathons | 3 | opportunities | off (dead) | https://devpost.com/hackathons.rss |
| Grants.gov new opportunities | 1 | opportunities | off (dead) | https://www.grants.gov/rss/GG_NewOppByAgency.xml |
| Nikkei Asia | 2 | geopolitics, semiconductor-industry | on | https://asia.nikkei.com/rss/feed/nar |
| SCMP China | 2 | geopolitics | on | https://www.scmp.com/rss/4/feed |
| Kyiv Independent | 2 | geopolitics, defence | off (dead) | https://kyivindependent.com/rss/ |
| ABC News Australia | 2 | geopolitics | on | https://www.abc.net.au/news/feed/51120/rss.xml |

Tier: 1 = official or primary, 2 = major reporting, 3 = specialist or commentary.

## YouTube channels (63)

| Domain | Channels |
|---|---|
| artificial-intelligence | Two Minute Papers · AI Explained · Yannic Kilcher |
| software-engineering | Fireship · ByteByteGo · ThePrimeTime |
| github-open-source | GitHub · The Linux Foundation · Changelog |
| quantum-computing | Qiskit · IBM Research · Sabine Hossenfelder |
| space | NASA · Scott Manley · Everyday Astronaut |
| defence | Perun · Task & Purpose · CSIS |
| cybersecurity | John Hammond · Seytonic · Black Hat |
| semiconductor-industry | Asianometry · TechTechPotato · High Yield |
| startups-venture-capital | Y Combinator · a16z · 20VC |
| government-policy | Sansad TV · Brookings Institution · PBS NewsHour |
| regional-subnational-government | DD News · The Hindu · ThePrint |
| geopolitics | CaspianReport · Council on Foreign Relations · WION |
| energy | International Energy Agency · Just Have a Think · Engineering with Rosie |
| shipping-logistics | What's Going On With Shipping? · Wendover Productions · FreightWaves |
| manufacturing-industrial-policy | Real Engineering · CNBC · Bloomberg Originals |
| leaders-people | Lex Fridman · Dwarkesh Patel · Stanford GSB |
| technology-companies | Bloomberg Technology · The Verge · TechCrunch |
| conferences | Google for Developers · Microsoft Developer · AWS Events |
| research | Quanta Magazine · Stanford Online · Machine Learning Street Talk |
| opportunities | freeCodeCamp · Google for Startups · Startup India |
| finance | Bloomberg Television · CNBC-TV18 · Patrick Boyle |

## Query and settings files

- GDELT: `config/gdelt_queries.yaml` (2-3 queries per domain + 5 grouped country sweeps)
- Google News: `config/gnews_queries.yaml` (2 queries per domain + 1 per country)
- Countries: `config/countries.yaml` (50 countries with regions and name/city/institution aliases)
- Topics: `config/taxonomy.yaml` (generated from spec 02 + `config/keywords_extra.yaml`)
- Run settings: `config/run.yaml` (domains and countries on/off; `python scripts/set_domains.py --show`)

## Environment

| Item | Value |
|---|---|
| Repo (local) | `C:\Users\Stavan Sheth\Downloads\M_Projects\news-brief` |
| Repo (GitHub, private) | https://github.com/StavanSheth/news-brief |
| Python | 3.12, virtual env `.venv` (`.venv\Scripts\python`) |
| Packages | `requirements.txt`: feedparser, trafilatura, youtube-transcript-api, yt-dlp, jinja2, pyyaml, truststore |
| API keys / env vars | None needed |
| Claude skill | `.claude/skills/news-brief/SKILL.md` (copy in `~/.claude/skills/news-brief/`) |
| Antigravity | `.agent/workflows/news-brief.md` |
| Gemini CLI | `.gemini/commands/news-brief.toml` and `GEMINI.md` |
| GitHub Actions | `.github/workflows/brief.yml` (collects raw news 06:00 and 18:00 IST) |
| Live page | https://claude.ai/artifact/HkhPBm3QERGdnGvDUT14c8 (id saved in `state.json`) |
| Drive folder | https://drive.google.com/drive/folders/1j26C43HpDn6D4jGBLci2ldVV2TANicBX |
| Local preview | run `python -m http.server 8765` inside `site/`, open http://127.0.0.1:8765 |

## Setup on a new machine

```
git clone https://github.com/StavanSheth/news-brief
cd news-brief
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python scripts\check_deps.py
```
