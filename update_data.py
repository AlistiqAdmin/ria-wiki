"""
update_data.py – Aktualizácia štatistických údajov krajín
Alistiq s.r.o. | IT Platforma pre lepšiu reguláciu RIA

Použitie:
    python update_data.py

Čo skript aktualizuje automaticky (z World Bank API):
    - Populácia (najnovší rok)
    - HDP v USD (prepočítané na EUR)
    - HDP na obyvateľa

Čo je potrebné aktualizovať manuálne (raz ročne):
    - DESI skóre a poradie (vychádza každoročne, zdroj: digital-strategy.ec.europa.eu)
    - UN EGDI skóre (vychádza každé 2 roky, zdroj: publicadministration.un.org)
    - iREG indikátory (OECD Regulatory Policy Outlook, každé 2 roky)
"""

import requests
import yaml
import json
from datetime import datetime
from pathlib import Path

# Mapovanie: kľúč v YAML → ISO kód World Bank API
KRAJINY = {
    "nemecko": "DE",
    "estonsko": "EE",
    "dansko": "DK",
    "holandsko": "NL",
    "rakusko": "AT",
    "cesko": "CZ",
    "polsko": "PL",
    "finsko": "FI",
    "irsko": "IE",
}

YAML_PATH = Path("data/krajiny.yml")
WB_API = "https://api.worldbank.org/v2/country/{iso}/indicator/{indicator}?format=json&mrv=1"

def get_world_bank(iso: str, indicator: str) -> float | None:
    """Stiahne najnovšiu hodnotu indikátora z World Bank API."""
    url = WB_API.format(iso=iso, indicator=indicator)
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        if data and len(data) > 1 and data[1]:
            return data[1][0].get("value")
    except Exception as e:
        print(f"  ⚠ Chyba pri sťahovaní {indicator} pre {iso}: {e}")
    return None

def get_eur_usd_rate() -> float:
    """Stiahne aktuálny kurz EUR/USD z ECB API."""
    try:
        url = "https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A?lastNObservations=1&format=jsondata"
        response = requests.get(url, timeout=10)
        data = response.json()
        rate = data["dataSets"][0]["series"]["0:0:0:0:0"]["observations"]["0"][0]
        return float(rate)
    except Exception:
        print("  ⚠ Nepodarilo sa stiahnuť kurz EUR/USD, používam fallback: 1.08")
        return 1.08

def main():
    print("=" * 60)
    print("Aktualizácia dát krajín – Alistiq RIA Wiki")
    print(f"Dátum: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
    print("=" * 60)

    # Načítaj existujúci YAML
    with open(YAML_PATH, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    # Stiahni kurz EUR/USD
    print("\nSťahujem kurz EUR/USD...")
    eur_usd = get_eur_usd_rate()
    print(f"  Kurz: 1 EUR = {eur_usd:.4f} USD")

    # Aktualizuj každú krajinu
    for krajina_key, iso in KRAJINY.items():
        print(f"\n{data[krajina_key]['vlajka']} {data[krajina_key]['nazov']} ({iso})")

        # Populácia (SP.POP.TOTL)
        pop = get_world_bank(iso, "SP.POP.TOTL")
        if pop:
            pop_mil = round(pop / 1_000_000, 2)
            data[krajina_key]["populacia_mil"] = pop_mil
            print(f"  ✓ Populácia: {pop_mil} mil.")

        # HDP v bežných USD (NY.GDP.MKTP.CD)
        gdp_usd = get_world_bank(iso, "NY.GDP.MKTP.CD")
        if gdp_usd:
            gdp_eur_mld = round(gdp_usd / eur_usd / 1_000_000_000, 0)
            data[krajina_key]["hdp_mld_eur"] = int(gdp_eur_mld)
            print(f"  ✓ HDP: {int(gdp_eur_mld)} mld. EUR")

        # HDP na obyvateľa v USD (NY.GDP.PCAP.CD)
        gdp_pc_usd = get_world_bank(iso, "NY.GDP.PCAP.CD")
        if gdp_pc_usd:
            gdp_pc_eur = round(gdp_pc_usd / eur_usd / 100) * 100
            data[krajina_key]["hdp_na_obyvatela_eur"] = int(gdp_pc_eur)
            print(f"  ✓ HDP/obyv.: {int(gdp_pc_eur):,} EUR")

    # Ulož aktualizovaný YAML
    # Pridaj komentár s dátumom aktualizácie
    header = f"# Centrálny súbor štatistík krajín\n"
    header += f"# Automaticky aktualizované (populácia, HDP): {datetime.now().strftime('%d.%m.%Y')}\n"
    header += f"# Manuálne aktualizovať: desi_skore, un_egdi, ireg_* (raz ročne)\n\n"

    with open(YAML_PATH, "w", encoding="utf-8") as f:
        f.write(header)
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False,
                  sort_keys=False, indent=2)

    print("\n" + "=" * 60)
    print("✓ Hotovo! Súbor data/krajiny.yml bol aktualizovaný.")
    print("\nČo skontrolovať manuálne (ak vyšli nové správy):")
    print("  - DESI 2025: digital-strategy.ec.europa.eu")
    print("  - UN EGDI 2026: publicadministration.un.org")
    print("  - OECD iREG 2025: oecd.org/regulatory-policy")
    print("=" * 60)

if __name__ == "__main__":
    main()