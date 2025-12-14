# Copyright (c) 2025 Ville Heikkiniemi
#
# This code is licensed under the MIT License.
# You are free to use, modify, and distribute this code,
# provided that the original copyright notice is retained.
#
# See LICENSE file in the project root for full license information.

from datetime import datetime, date, timedelta
import re
import os
import re

def muunna_tiedot(tietue:list) -> list:
    """Muuntaa tietueen tiedot haluttuun muotoon.

    Args:
        tietue (list): Lista, joka sisältää päivämäärän ja muita tietoja.

    Returns:
        list: Muunnettu lista, jossa päivämäärä on datetime-objekti.
    """
    date_str = tietue[0].strip()
    dt = None
    """ etsitään ISO-muotoista päivämäärää"""
    try:
        dt = datetime.fromisoformat(date_str)
    except Exception:
        """etsitään yleisiä päivämäärämuotoja"""
        d = parse_date_from_text(date_str)
        if not d:
            raise ValueError(f"Tuntematon päivämäärämuoto: {date_str}")
        """ etsii kellonaikoja muodossa HH:MM"""
        m = re.search(r"(\d{1,2}:\d{2})", date_str)
        if m:
            t = datetime.strptime(m.group(1), "%H:%M").time()
            dt = datetime.combine(d, t)
        else:
            dt = datetime.combine(d, datetime.min.time())

    return [
        dt,
        float(tietue[1].replace(',', '.')),
        float(tietue[2].replace(',', '.')),
        float(tietue[3].replace(',', '.')),
    ]

def raportti_tiedostoon(sisalto: str, tiedosto: str = "raportti.txt"):
    if not sisalto or not sisalto.strip():
        print("Raportti on tyhjä — ei kirjoiteta tiedostoon.")
        return
    script_dir = os.path.dirname(os.path.abspath(__file__))
    polku = os.path.join(script_dir, tiedosto)
    with open(polku, "w", encoding="utf-8") as f:
        f.write(sisalto)
    print(f"Raportti kirjoitettu: {polku} ({len(sisalto)} merkkiä)")

def parse_date_from_text(text):
    """ Etsi yleisiä päivämäärämuotoja: YYYY-MM-DD, DD.MM.YYYY, DD/MM/YYYY"""
    patterns = [
        (r"(\d{4}-\d{2}-\d{2})", "%Y-%m-%d"),
        (r"(\d{2}\.\d{2}\.\d{4})", "%d.%m.%Y"),
        (r"(\d{2}/\d{2}/\d{4})", "%d/%m/%Y"),
        (r"(\d{4}\.\d{2}\.\d{2})", "%Y.%m.%d"),
    ]
    for pat, fmt in patterns:
        m = re.search(pat, text)
        if m:
            try:
                return datetime.strptime(m.group(1), fmt).date()
            except Exception:
                continue
    return None

def lue_data(tiedoston_nimi:str) -> list:
    """Lukee dataa CSV-tiedostosta ja muuntaa sen haluttuun muotoon"""
    tietokanta = []
    """oletetaan että csv on samaan kansioon kuin skripti"""
    polku = os.path.join(os.path.dirname(os.path.abspath(__file__)), tiedoston_nimi)
    try:
        with open(polku, "r", encoding="utf-8") as f:
            next(f)  """ohitetaan otsikkorivi"""
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = [p.strip() for p in line.split(';')]
                if len(parts) < 4:
                    print(f"Hyppää rivi (väärä muoto): {line}")
                    continue
                try:
                    tietokanta.append(muunna_tiedot(parts))
                except Exception as e:
                    print(f"Rivin muunnos epäonnistui: {e}  — rivi: {line}")
    except FileNotFoundError:
        print(f"Tiedostoa ei löydy: {polku}")
        return []
    except Exception as e:
        print(f"Virhe tiedoston lukemisessa: {e}")
        return []
    return tietokanta

"""Palauttaa dictin: päivämäärä -> vuorokauden keskilämpötila (float)."""
def laske_vuorokauden_keskilampot(data: list) -> dict:
    temps = {}
    for r in data:
        d = r[0].date()
        temps.setdefault(d, []).append(r[3])
    return {d: sum(vals)/len(vals) for d, vals in temps.items()}

def format_num_fi(value: float) -> str:
    """Palauttaa luvun suomalaisessa muodossa: välilyönti tuhansierottimena ja pilkku desimaalierottimena."""
    return f"{value:,.3f}".replace(",", " ").replace(".", ",")

def format_year_report(year: int, total_net_kul: float, total_net_tuo: float, avg_temp: float, rows: int) -> str:
    now = datetime.now().strftime("%d.%m.%Y %H:%M")
    lines = []
    lines.append(f"Raportti — Vuosi {year}")
    lines.append(f"Laadittu: {now}")
    lines.append("")
    lines.append("YHTEENVETO")
    lines.append("-" * 48)
    lines.append(f"Rivejä analysoitu: {rows}")
    lines.append(f"Netto-kulutus:   {format_num_fi(total_net_kul)} kWh")
    lines.append(f"Netto-tuotanto:  {format_num_fi(total_net_tuo)} kWh")
    lines.append(f"Vuoden keskilämpötila (keskiarvo): {avg_temp:.1f} °C")
    lines.append("-" * 48)
    return "\n".join(lines)

def format_month_report(year: int, month: int, rows: list) -> str:
    finn_months = ["tammikuu","helmikuu","maaliskuu","huhtikuu","toukokuu","kesäkuu",
                   "heinäkuu","elokuu","syyskuu","lokakuu","marraskuu","joulukuu"]
    month_name = finn_months[month-1]
    days = {}
    temps = {}
    for r in rows:
        d = r[0].date()
        days.setdefault(d, []).append(r)
        temps.setdefault(d, []).append(r[3])

    days_count = len(days)
    """ tuotanto - kulutus (netto)"""
    total_net_balance = sum((r[2] - r[1]) for r in rows)
    total_net_kul = sum(max(r[1] - r[2], 0) for r in rows)
    total_net_tuo = sum(max(r[2] - r[1], 0) for r in rows)
    avg_net_per_day = total_net_balance / days_count if days_count else 0.0
    avg_day_temp = (sum(sum(v)/len(v) for v in temps.values()) / days_count) if days_count else 0.0

    net_per_day = {d: sum((r[2] - r[1]) for r in rs) for d, rs in days.items()}
    best_day = max(net_per_day.items(), key=lambda x: x[1]) if net_per_day else (None, 0.0)
    worst_day = min(net_per_day.items(), key=lambda x: x[1]) if net_per_day else (None, 0.0)

    def signed_fmt(v: float) -> str:
        sign = "+" if v >= 0 else "-"
        return f"{sign}{format_num_fi(abs(v))}"

    lines = []
    lines.append(f"Kuukausiraportti — {month_name.capitalize()} {year}")
    lines.append(f"Laadittu: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
    lines.append("")
    lines.append("YHTEENVETO (netto = tuotanto - kulutus)")
    lines.append("-" * 48)
    lines.append(f"Rivejä analysoitu: {len(rows)}")
    lines.append(f"Päiviä analysoitu: {days_count}")
    lines.append(f"Netto-yhteissaldo (kk): {signed_fmt(total_net_balance)} kWh")
    lines.append(f"Netto-kulutus (kk):   {format_num_fi(total_net_kul)} kWh")
    lines.append(f"Netto-tuotanto (kk):  {format_num_fi(total_net_tuo)} kWh")
    lines.append(f"Keskiarvo per päivä (netto): {signed_fmt(avg_net_per_day)} kWh")
    lines.append(f"Vuorokauden keskilämpötila (keskiarvo): {avg_day_temp:.1f} °C")
    if best_day[0]:
        lines.append(f"Suurin nettotuotantopäivä: {best_day[0].isoformat()} = {format_num_fi(best_day[1])} kWh")
    if worst_day[0]:
        lines.append(f"Suurin nettokulutuspäivä: {worst_day[0].isoformat()} = {format_num_fi(abs(worst_day[1]))} kWh")
    lines.append("-" * 48)
    return "\n".join(lines)

"""tästä alkaa pääfunktio"""
def main():
    print("Käynnistetään raportti.py")
    print("Scriptin polku:", os.path.abspath(__file__))
    print("Nykyinen työskentelyhakemisto (cwd):", os.getcwd())

    tiedoston_nimi = '2025.csv'
    data = lue_data(tiedoston_nimi)
    print(f"Löytyi rivejä: {len(data)}")
    if not data:
        print("Ei dataa. Varmista että 2025.csv on samassa kansiossa kuin skripti tai käynnistä skripti oikeasta hakemistosta.")
        return

    raportti_sisalto = ""
    while True:
        print("\nValitse raporttityyppi:")
        print("1) Päiväkohtainen yhteenveto aikaväliltä")
        print("2) Kuukausikohtainen yhteenveto")
        print("3) Vuosiyhteenveto")
        print("4) Lopeta")
        try:
            valinta = int(input("Anna valinta (1-4): ").strip())
        except Exception:
            print("Virheellinen syöte.")
            continue

        if valinta == 1:
            alkuteksti = input("Anna alkupäivä (esim. 01.08.2025 tai 2025-08-01): ").strip()
            lopputeksti = input("Anna loppupäivä (esim. 31.08.2025): ").strip()
            alkupaiva = parse_date_from_text(alkuteksti)
            loppupaiva = parse_date_from_text(lopputeksti)
            if not alkupaiva or not loppupaiva:
                print("Päivämäärää ei tunnistettu. Käytä muotoa DD.MM.YYYY tai YYYY-MM-DD.")
                continue
            if alkupaiva > loppupaiva:
                print("Alkupäivä on loppupäivää uudempi.")
                continue

            valitut = [r for r in data if alkupaiva <= r[0].date() <= loppupaiva]
            if not valitut:
                print("Ei rivejä valitulla aikavälillä.")
                raportti_sisalto = ""
                continue

            """ryhmitetään rivit päivien mukaan"""
            paivat = {}
            for r in valitut:
                d = r[0].date()
                paivat.setdefault(d, []).append(r)

            """per-päiväiset laskelmat"""
            per_day_lines = []
            day_summaries = []
            for d in sorted(paivat):
                rows = paivat[d]
                net_balance = sum((r[2] - r[1]) for r in rows)            """tuotanto - kulutus (netto)"""
                net_kul = sum(max(r[1] - r[2], 0) for r in rows)
                net_tuo = sum(max(r[2] - r[1], 0) for r in rows)
                avg_temp = sum(r[3] for r in rows) / len(rows)
                day_summaries.append((d, net_balance, net_kul, net_tuo, avg_temp))
                per_day_lines.append(f"{d.isoformat():10}  {net_balance:>+10.3f} kWh   kul:{net_kul:8.3f}   tuo:{net_tuo:8.3f}   temp:{avg_temp:5.1f}°C")

            """yhteenveto päiväkohtaisista tiedoista"""
            total_net = sum(s[1] for s in day_summaries)
            total_kul = sum(s[2] for s in day_summaries)
            total_tuo = sum(s[3] for s in day_summaries)
            avg_day_temp = sum(s[4] for s in day_summaries) / len(day_summaries)
            best_day = max(day_summaries, key=lambda x: x[1])
            worst_day = min(day_summaries, key=lambda x: x[1])

            """mukavampaa lukea tätä"""
            header = [
                f"Kuitti: Päiväkohtainen yhteenveto {alkupaiva.isoformat()} — {loppupaiva.isoformat()}",
                f"Laadittu: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
                "-" * 72,
                "PVM        | Netto(kWh)   | Kulutus(kWh) | Tuotanto(kWh) | Vuorokauden keski°C",
                "-" * 72,
            ]
            body = header + per_day_lines + [
                "-" * 72,
                f"YHTEENVETO: Rivejä (tunteja): {len(valitut)}   Päiviä: {len(day_summaries)}",
                f"Kokonaisnetto (tuotanto - kulutus): {format_num_fi(total_net)} kWh",
                f"Netto-kulutus yhteensä: {format_num_fi(total_kul)} kWh",
                f"Netto-tuotanto yhteensä: {format_num_fi(total_tuo)} kWh",
                f"Päivien keskilämpötila (keskiarvo): {avg_day_temp:.1f} °C",
                f"Suurin nettotuotantopäivä: {best_day[0].isoformat()} = {format_num_fi(best_day[1])} kWh",
                f"Suurin nettokulutuspäivä: {worst_day[0].isoformat()} = {format_num_fi(abs(worst_day[1]))} kWh",
            ]

            raportti_sisalto = "\n".join(body)
            
            print(raportti_sisalto)

        elif valinta == 2:
            """kuukausikohtainen yhteenveto"""
            try:
                kuukausi = int(input("Anna kuukauden numero (1–12): "))
                vuosi = int(input("Anna vuosi (esim. 2025): "))
            except Exception:
                print("Virheellinen syöte.")
                continue
            paivat = [r for r in data if r[0].month == kuukausi and r[0].year == vuosi]
            if not paivat:
                print("Ei rivejä valitulla kuukaudella.")
                raportti_sisalto = ""
                continue
            raportti_sisalto = format_month_report(vuosi, kuukausi, paivat)
            print(raportti_sisalto)

        elif valinta == 3:
            """vuosikohtainen yhteenveto"""
            r2025 = [r for r in data if r[0].year == 2025]
            if not r2025:
                print("Ei tietoja vuodelle 2025.")
                raportti_sisalto = ""
                continue
            total_net_kul = sum(max(r[1] - r[2], 0) for r in r2025)
            total_net_tuo = sum(max(r[2] - r[1], 0) for r in r2025)
            avg_temp = sum(r[3] for r in r2025) / len(r2025)
            raportti_sisalto = format_year_report(2025, total_net_kul, total_net_tuo, avg_temp, len(r2025))
            print(raportti_sisalto)

        elif valinta == 4:
            print("Lopetetaan.")
            break
        else:
            print("Valinta ei kelpaa.")
            continue

        try:
            toinen = int(input("1) Kirjoita raportti tiedostoon  2) Jatka  3) Lopeta: ").strip())
        except Exception:
            continue
        if toinen == 1:
            raportti_tiedostoon(raportti_sisalto, "raportti.txt")
        elif toinen == 3:
            break

if __name__ == "__main__":
    main()
