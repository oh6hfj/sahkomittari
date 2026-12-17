# Sähkömittari – HAN P1

Selainpohjainen sähkömittari, joka lukee kulutustiedot sähkömittarin HAN P1 -portista ja näyttää ne kahdella tavalla:

- **Valmet** – vanha Ferraris-mittari. Alumiinikiekko pyörii todellisen tehon mukaan (oletus 300 r/kWh, kuten
  Valmet Y8:ssa) ja rullalaskuri näyttää kokonaiskulutuksen (1.8.0). Kun aurinkopaneelit syöttävät verkkoon,
  kiekko pyörii taaksepäin.
- **Landis+Gyr E360** – nykyinen etäluettava mittari. LCD selaa rekisterit kuten oikea mittari (vihreä
  painike selaa käsin), punainen LED vilkkuu 1000 imp/kWh. Vieressä näyttötaulu: vaihekohtaiset jännitteet,
  virrat ja tehot, kokonaisteho sekä osto- ja myyntienergia.

**Avaa:** https://oh6hfj.github.io/sahkomittari/ (puhelimella tai koneella, samassa kotiverkossa kuin P1-lukija)

Koko sovellus on yksi tiedosto: `index.html`. Ei asennuksia, ei ulkoisia kirjastoja.

## Käyttö

1. Avaa sivu yllä olevasta linkistä tai avaa `index.html` selaimessa. Ensimmäisellä kerralla asetukset
   aukeavat itsestään. Ilman osoitetta sivu on **demotilassa** (simuloitu omakotitalo). Ilman osoitetta se käynnistyy **demotilaan** (simuloitu omakotitalo).
2. Paina ⚙ ja anna P1-lukijan **IP-osoite** sekä tyyppi.
3. **Kopioi jakolinkki** antaa osoitteen, jossa IP on mukana, esim.
   `index.html?ip=192.168.1.50&type=hw&view=valmet`. Asetukset tallentuvat myös selaimeen.

URL-parametrit: `ip`, `type` (`hw` | `bridge` | `custom`), `path`, `view` (`valmet` | `lg`),
`interval` (s), `rkwh` (kiekon vakio), `demo=1`.

## Tuetut P1-lukijat

| Lukija | Asetus | Polku |
|---|---|---|
| HomeWizard P1 -mittari (paikallinen API päällä) | HomeWizard | `/api/v1/data` |
| Cozify HAN -lukija (sarjanumero haetaan myös `/meter/id`:stä) | Cozify HAN | `/meter` |
| Mikä tahansa raakatelegrammia (OBIS/DSMR) HTTP:llä antava laite | Muu laite | laitteen polku |
| JSON, jonka avaimina OBIS-koodit (`1-0:1.7.0` tms.) | Muu laite | laitteen polku |
| USB-P1-kaapeli tai TCP-telegrammilukija | P1-silta (`p1_bridge.py`) | `/data` |

Muoto tunnistetaan vastauksesta automaattisesti. Luetut OBIS-koodit: 1.8.0 / 2.8.0 (energia),
1.7.0 / 2.7.0 (kokonaisteho), 32/52/72.7.0 (jännite L1–L3), 31/51/71.7.0 (virta),
21/41/61.7.0 ja 22/42/62.7.0 (vaiheteho osto/myynti).

## P1-silta (`p1_bridge.py`)

Selain ei osaa lukea sarjaporttia eikä raakaa TCP:tä, ja jotkut laitteet eivät salli selaimen hakuja (CORS).
Silta ratkaisee molemmat. Pyörii esim. Raspberry Pi:ssä (Python 3.8+):

```
python3 p1_bridge.py --serial /dev/ttyUSB0          # USB-P1-kaapeli (pip install pyserial)
python3 p1_bridge.py --tcp 192.168.1.60:8088        # TCP-telegrammilukija
python3 p1_bridge.py --url http://192.168.1.50/api/v1/data   # välitys HTTP-laitteelle
```

Avaa sitten `http://<raspin IP>:8080/` – silta tarjoilee myös mittarisivun, joka hakee datan automaattisesti
samasta osoitteesta. Kaikki kodin laitteet voivat käyttää tätä samaa osoitetta.

## Windows: sivu paikalliselta palvelimelta (`serve.ps1`)

HomeWizard sallii selainhaut (`Access-Control-Allow-Origin: *`), joten siltaa ei tarvita. Jos selain kuitenkin
estää haun, kun `index.html` avataan tiedostona (`file://`), jaa sivu paikallisesti ilman asennuksia:

```
powershell -ExecutionPolicy Bypass -File serve.ps1
```

ja avaa `http://localhost:8099/?ip=192.168.1.50`.

## Huomioita

- GitHub Pages -sivu on `https://`-osoitteessa, mutta HomeWizard vastaa vain `http://`-osoitteessa.
  Chrome (Android, Windows, Mac) sallii tämän kotiverkon laitteisiin, kun käyttäjä hyväksyy kysymyksen
  *lähiverkon laitteiden käytöstä* (Local Network Access). Sivu merkitsee pyynnön `targetAddressSpace: "local"`.
  Samsung Internet, Firefox ja iPhonen selaimet (WebKit) estävät tällaisen haun. Niissä sivu näyttää ilmoituksen
  ja Androidilla napin, joka avaa mittarin Chromessa IP-osoitteen kanssa. iPhonella avaa sivu sillan kautta
  (`p1_bridge.py`).
- Mittari toimii vain samassa kotiverkossa kuin P1-lukija.
- Mittari lähettää telegrammin yleensä 10 s välein. Laskuri ja kiekko liikkuvat lukemien välissä tehon mukaan,
  ja laskuri tarkentuu aina uuteen lukemaan (se ei koskaan pyöri taaksepäin).
