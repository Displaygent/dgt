# dgt/0.8-candidate (facets-r1) summary

Generated from `registry.json`. Candidate vocabulary, not an external standard. If this file and the JSON differ, the JSON wins.

## Version-marked subtypes (only valid with the `8c:` mark)

| code part | label | 한국어 | engagements |
|---|---|---|---|
| `gx-??-dgam` | digital game (non-puzzle or genre unstated) | 디지털 게임(퍼즐 외·장르 미확인) | li, su, di |
| `cx-??-dvid` | film or drama work | 영화·드라마 작품 | li, su, rn, di, uk |
| `cx-??-eprf` | staged performance | 무대 공연 | tk, di |
| `px-??-dwtn` | webtoon | 웹툰 | li, su, rn, di, uk |
| `px-??-dwnv` | web novel | 웹소설 | li, su, rn, di, uk |
| `ax-??-pclo` | clothing garment | 의류 | sa, rn, di, uk |
| `ed-??-sskl` | instructor-led skill or subject course | 강사 진행 기술·교과 강좌 | en, di |
| `bx-??-sprs` | personal care service | 미용·개인관리 서비스 | sv, ap, rs, di |

## Facet sets

### tested-candidate (24)

| set | subtypes | keys (`*` = required, `[]` = list) |
|---|---|---|
| game | gx-dpuz, gx-dgam | `g`\*[] genre / 장르: act action, adv adventure, puz puzzle, rhy rhythm, rpg role-playing, sim simulation, spo sports and racing, str strategy<br>`k`\* content kind / 콘텐츠 종류: base base game, demo demo, dlc downloadable add-on<br>`pm`[] play mode / 플레이 방식: coop cooperative, solo single player, vs competitive |
| video-work | cx-dvid | `g`\*[] genre / 장르: act action, com comedy, crm crime, dra drama, fan fantasy, hor horror, rom romance, sf science fiction, thr thriller<br>`m`\* medium / 매체: film film, serie series<br>`st`\*[] style / 표현 양식: anim animation, doc documentary, live live-action fiction |
| screening | cx-eflm | `g`\*[] genre / 장르: act action, com comedy, crm crime, dra drama, fan fantasy, hor horror, rom romance, sf science fiction, thr thriller<br>`st`[] style / 표현 양식: anim animation, doc documentary, live live-action fiction |
| music | mx-dmus, mx-econ | `g`\*[] music genre / 음악 장르: clas classical, elec electronic, folk folk and traditional, hiph hip-hop, jazz jazz, ost soundtrack, pop pop, rnb R&B and soul, rock rock and metal |
| stage | cx-eprf | `f`\* performance form / 공연 형식: circ circus and physical show, danc dance, musi musical, opra opera, play play, stnd stand-up comedy |
| serial | px-dwtn, px-dwnv | `g`\*[] genre / 장르: act action and martial arts, com comedy, dra drama, fan fantasy, hor horror, mys mystery and thriller, rom romance, sf science fiction, slif slice of life |
| book | px-pbok, px-dbok | `f`\* book form / 글 형식: comic comics, essay essay, nonf nonfiction, novel novel, poem poetry, refr study and reference<br>`g`[] fiction genre / 서사 장르: act action and martial arts, com comedy, dra drama, fan fantasy, hor horror, mys mystery and thriller, rom romance, sf science fiction, slif slice of life |
| restaurant | fx-sdin | `cu`\*[] cuisine / 요리 계열: chn Chinese, cof cafe and dessert, jpn Japanese, kor Korean, mex Mexican and Latin American, sas South Asian, sea Southeast Asian, wst Western<br>`sf`[] serving form / 제공 형태: buf buffet, cnt counter seating, crs course meal, self self-service, tbl table service |
| prepared-meal | fx-pmea | `cu`\*[] cuisine / 요리 계열: chn Chinese, cof cafe and dessert, jpn Japanese, kor Korean, mex Mexican and Latin American, sas South Asian, sea Southeast Asian, wst Western<br>`rs` readiness / 섭취 준비: heat reheat before eating, rdy ready to eat |
| packaged-food | fx-ppkg | `c`\* food group / 식품군: bev beverage, dairy dairy, grain grain, noodle and bakery, meal convenience meal, prot meat, seafood and bean protein, sauce seasoning and sauce, snack snack, vegf fruit and vegetable<br>`st` storage class / 보관: amb ambient, chl chilled, frz frozen |
| shelf | hx-pshf | `m`[] material / 재질: glas glass, metal metal, plas plastic, wood wood<br>`u`\*[] use / 용도: book books, disp display, kitc kitchen, stor general storage, wear clothes and shoes |
| footwear | ax-psho | `au` age group / 연령군: adult adult, child child<br>`ct` cut / 성별 구분: men men, uni unisex, wom women<br>`u`\*[] use / 용도: casu casual, form formal, hike hiking, run running, sport other sports, work work |
| clothing | ax-pclo | `au` age group / 연령군: adult adult, child child<br>`ct` cut / 성별 구분: men men, uni unisex, wom women<br>`gt`\* garment type / 의류 종류: btm bottom, dres dress, innr underwear and sleepwear, outer outerwear, suit suit, top top<br>`u`[] use / 용도: casu casual, form formal, sport sports, work work |
| storage | ex-pssd | `if`\*[] interface / 접속 규격: nvme NVMe, sata SATA, sd SD family, usb USB<br>`md`\* medium / 저장 매체: card memory card, hdd hard disk, ssd solid state drive, udrv USB flash drive |
| personal-care | bx-sprs | `sk`\*[] service kind / 서비스 종류: hair hair, lash lash and brow, makup makeup, mass non-medical massage, nail nail, skin non-medical skin care |
| ebike | tx-pbik | `fd` foldable / 접이식: n no, y yes<br>`u`\* use / 용도: cargo cargo, city city, mtb mountain, road road |
| rail | tx-srai | `rc`\* rail class / 철도 등급: hsr high-speed, intc intercity, urbn urban and commuter |
| taxi | tx-stax | `vc`\*[] vehicle class / 차량 유형: large large capacity, prem premium, std standard, whch wheelchair accessible |
| delivery | tx-sdel | `cg`[] cargo kind / 화물 종류: bulk bulky, cold temperature-controlled, docs documents, prcl parcel<br>`rg`\*[] range / 배송 범위: dom domestic, intl international |
| lodging | lx-slod | `rm`[] room type / 객실 유형: dbl double, dorm dormitory, fam family, sgl single, suite suite, twin twin<br>`st`\*[] stay type / 숙소 유형: camp camping, gsth guesthouse and hostel, hanok hanok, hotel hotel, motel motel, pens pension, resrt resort |
| language-course | ed-slng | `dl`[] delivery mode / 수업 방식: inp in person, onl online<br>`ln`\*[] target language / 학습 언어: de German, en English, es Spanish, fr French, ja Japanese, ko Korean, zh Chinese<br>`lv`[] level / 수준: adv advanced, beg beginner, mid intermediate |
| skill-course | ed-sskl | `dl`[] delivery mode / 수업 방식: inp in person, onl online<br>`lv`[] level / 수준: adv advanced, beg beginner, mid intermediate<br>`sb`\* subject / 과목: acad academic and exam, arts art and craft, biz business skills, code coding and IT, cook cooking, musc music, sport sports |
| health-screening | hc-shsc | `pg`\*[] screening program / 검진 범위: dent dental, empl employment, gen general, targ targeted |
| software | sx-dsft | `fn`\*[] function / 업무 기능: acct accounting, colab collaboration, crm customer and sales, dev developer tools, media media creation, ofc office and documents, sec security, shop commerce operations<br>`us`[] intended user / 대상 사용자: biz business, indv individual |

### HOLD (13)

Not decodable: any facet on these subtypes is rejected. Listed for review only.

| set | subtypes | keys (`*` = required, `[]` = list) |
|---|---|---|
| appliance | hx-papp, hx-sarp | `fn`\*[] function group / 기능군: air air quality, clean cleaning and washing, cook cooking, cool cooling, heat heating |
| alteration | ax-salt | `op`\*[] operation / 수선 작업: hem hemming, mend mending, size resizing, zip zipper and hardware |
| phone | ex-pphn | `os`\* operating system / 운영체제: and Android, ios iOS |
| phone-repair | ex-srep | `os`[] operating system / 운영체제: and Android, ios iOS<br>`rp`\*[] repair area / 수리 부위: batt battery, board mainboard, cam camera, port port, scrn screen, water water damage |
| device | ex-pdev | `fn`\*[] device function / 기기 기능: audio audio, cam camera, netw networking, pc computer, perp peripheral, tabl tablet, wear wearable |
| cosmetic | bx-plot | `ar`\*[] application area / 사용 부위: body body, face face, hair hair, hand hands and feet |
| apartment | re-vapt | `br`\* bedrooms / 침실 구성: br1 one bedroom, br2 two bedrooms, br3p three or more bedrooms, stud studio |
| self-storage | re-vsto | `cc` climate control / 온습도 관리: n no, y yes<br>`ut`\* unit kind / 보관 단위: box container, lockr locker, room room |
| illustration-sw | sx-dill | `gk`\*[] graphics kind / 그래픽 방식: rast raster, td 3D, vect vector |
| design-work | dx-sgra | `dk`\*[] deliverable / 산출물: char character and illustration, logo logo and identity, pack packaging, prnt print, ui screen UI |
| poster | dx-dpos | `u`\* use / 용도: deco decoration, edu education, promo promotion |
| museum | cx-vmus | `th`\*[] theme / 주제: art art, child children, hist history, natr nature, sci science and technology |
| discovery-info | ix-dinf | `sc`[] information scope / 정보 범위: biz business information, prod product information |

## Constraints

- **C1**: marked code must add information: a plain-code subtype needs at least one facet with a value or ~; gx dpuz with only g=puz+ (or only ? otherwise) is rejected
- **C2**: gx dpuz: g must be a list containing puz (never ?, ~)
- **C3**: gx dgam: g must not contain puz
- **C4**: px pbok/dbok: if f is essay, nonf, poem or refr then g is omitted or ~
- **C5**: px book: g=~ only when f is asserted as essay, nonf, poem or refr (not with novel, comic or f=?)
- **C6**: cx dvid/eflm: g=~ only when st includes doc
- **C7**: ex pssd: every if value must be allowed for md: ssd -> nvme,sata,usb; hdd -> sata,usb; card -> sd; udrv -> usb. if md=? no restriction
