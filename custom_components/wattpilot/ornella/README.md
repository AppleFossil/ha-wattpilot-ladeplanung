# Ladeplanung: Vorbereitung

Dieses Paket enthält die Vorlagen für Ladeplanung, SOC und eine Dashboard-Ansicht. Die persönlichen Werte werden in einer getrennten JSON-Datei außerhalb von `custom_components` gespeichert. `settings.example.json` ist ein leeres Beispiel. Zusätzlich sind LICENSE_PLATE und WALLBOX_TITLE einzutragen. Die Zuordnungen sind installationsspezifisch; ihre Bedeutung ist unten beschrieben.

## Karte im Dashboard auswählen

Nach Installation der Wattpilot-Integration und dem Laden der Ressource im Dashboard: Dashboard bearbeiten → Sektion hinzufügen oder bestehende Sektion bearbeiten → Karte hinzufügen → nach „Ladeplanung“ suchen. Die Karte heißt „Ladeplanung – Strompreis und Ladefenster“. Im visuellen Editor die Sensoren für Fahrzeug-SOC, Aktualisierungszeitpunkt, Strompreis und angeschlossenes Fahrzeug auswählen. Bereits vorhandene zusätzliche Karten unter „Weitere Einstellungen“ bleiben erhalten. Die Karte benötigt die separat eingerichteten Ladeplan- und SOC-Pakete.

Bei einem Wechsel von einer bisherigen manuellen Version die alte `/local/openai-ev-charge-card.js`-Ressource entfernen und den Browser neu laden. Andernfalls kann die alte Karte ohne visuellen Editor zuerst geladen werden.

## Installation und Aktualisierung

1. Sicherung von Home Assistant und dem bestehenden Dashboard erstellen. Vor dem Umstieg prüfen, dass keine älteren Ladeplan- oder SOC-Automationen parallel aktiv sind. Dieser Schritt kann nicht allein durch Prüfung von Dateinamen garantiert werden.
2. In Home Assistant muss ein Ordner `/config/packages` vorhanden sein und in der bestehenden `homeassistant:`-Konfiguration müssen Pakete eingebunden sein, beispielsweise mit `packages: !include_dir_named packages`. Eine vorhandene `homeassistant:`-Sektion ergänzen, nicht doppelt anlegen.
3. Die private JSON-Datei nach `/config/ornella-private.json` kopieren. Sie gehört weder ins Repository noch in das HACS-Paket.
4. Zunächst den Installationsplan aufrufen:

   ```sh
   python3 /config/custom_components/wattpilot/ornella/install_ornella.py /config/ornella-private.json /config
   ```

5. Nach Prüfung des Plans dieselbe Zeile mit `--apply` ausführen. Das Werkzeug erstellt zwei Paketdateien und `/config/ornella-dashboard-view.yaml`. Es bricht ab, wenn Dateien mit denselben Namen bereits vorhanden sind. Bestehende Installationen müssen separat und bewusst migriert werden.
6. Die Datei `ornella-dashboard-view.yaml` enthält eine einzelne Dashboard-Ansicht als JSON (zugleich gültiges YAML). Die Ansicht kontrolliert in ein eigenes Dashboard übernehmen; niemals das vorhandene gesamte Dashboard damit ersetzen. Für die Fahrzeug- und Zusatzkarten werden die entsprechenden Integrationen und Frontend-Karten benötigt.
7. Home-Assistant-Konfiguration prüfen und neu starten. Anschließend die Entitäten prüfen und die Start- und Stoppfunktion unter Aufsicht testen.

Die Ladeplan-Karte wird automatisch durch die Integration registriert. Vor dem Umstieg die alte `/local/openai-ev-charge-card.js`-Ressource entfernen, damit nicht zwei Versionen derselben Karte geladen werden. Die Karte verwendet die Parameter `soc_entity`, `soc_updated_entity`, `price_entity` und `plug_entity` aus der erzeugten Ansicht.

HACS aktualisiert die Integrationsdateien und die integrierte Karte. Bereits erzeugte Paketdateien oder Dashboard-Ansichten werden nicht automatisch überschrieben oder aktualisiert. Der Installer verweigert bei erneuter Ausführung vorhandene Dateien; Änderungen müssen nach Prüfung gesondert migriert werden. Eine echte Wallbox wurde mit dieser Fassung noch nicht durchgängig getestet.

## Zuordnung der privaten Einstellungen

| Schlüssel | Bedeutung |
| --- | --- |
| VALUE_01 | Binärsensor: Wallbox lädt |
| VALUE_02 | Binärsensor: Fahrzeug angesteckt |
| VALUE_03 | Wallbox-Schaltfläche: Laden starten |
| VALUE_04 | Wallbox-Schaltfläche: Laden stoppen |
| VALUE_05 | Wallbox-Zahl: maximaler Ladestrom |
| VALUE_06 | Wallbox-Auswahl: Lademodus |
| VALUE_07 | Wallbox-Auswahl: Phasenumschaltung |
| VALUE_08 | Fahrzeug-Sensor: Akkuladestand |
| VALUE_09 | Fahrzeug-Sensor: Zeitpunkt der letzten Aktualisierung |
| VALUE_10 | Strompreissensor mit erwarteten Tarifdaten |
| VALUE_11 | Wallbox-Sensor: insgesamt geladene Energie |
| VALUE_12 | Wallbox-Sensor: interner Fehler |
| VALUE_13 | Wallbox-Sensor: Ladeleistung |
| VALUE_14 | Geräte-ID der Wallbox |
| VALUE_15 | Geräte-ID des Fahrzeugs |
| VALUE_16 | ID des hochgeladenen Dashboard-Bildes |
| VEHICLE_NAME | Fahrzeugbezeichnung |
| LICENSE_PLATE | Kennzeichen für die Fahrzeugkarte |
| WALLBOX_TITLE | Titel für die Wallbox-Karte |
