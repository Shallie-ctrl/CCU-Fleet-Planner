# CCU Fleet Planner by CLIN

0.5.0-beta.4.2 · 21.12.2026 · Vorabversion für den Update-Test

## 0.5.0-beta.4.2 · Vier Wege zur Wunschflotte

- **Sofortkauf** berücksichtigt freigegebenen Besitz und eine Stunde gültige eigene Bestätigungen mit Stückzahl. Die Schätzung aus dem Shopstand bleibt separat.
- **Geduldig sammeln** zeigt Warbond-Kandidaten und fehlende Angebote. Eine offene Verbindung wird als Wertdifferenz berechnet. Für unbelegte Lücken ab 1.000 USD Zielwert oder ohne Verkaufshistorie wird keine Sammelverbindung ergänzt.
- **Maximales Sparpotenzial** ergänzt früher erfasste Warbond-CCUs bei unverändertem Standardwert. Der frühere Schiffspreis zählt nicht als CCU. Angebote verschiedener Tage müssen nie gleichzeitig verfügbar sein.
- **Theoretische Planung** verwendet Referenzwerte, freigegebenen Bestand und manuelle Angebote auch ohne aktivierte Shop-Schätzungen. Ein angenommener LTI-Start setzt ein Modell mit LTI-Hinweis voraus. Versicherung und Kaufbarkeit bleiben unbestätigt. Standard-Zwischenstufen ohne Preisvorteil werden weggelassen. Eigene CCUs können über angenommene Zwischenstufen angeschlossen werden.

Bei fehlender Shopkette erscheint die Alternative direkt unter Wunschflotte. Jede Strategie plant alle Ziele gemeinsam. Die Summen sind Alternativen und dürfen nicht addiert werden. Historische und theoretische Schritte bleiben aus der aktuellen Einkaufsliste und den Kaufbestätigungen heraus. Die CCU-Fähigkeit und den Endpreis bei RSI prüfen.

Grundlage ist das GitHub-Quellpaket der Beta 4.1. Ein direkter Abgleich mit dem aktuellen main war in der Entwicklungsumgebung nicht möglich. Die drei Masterprompts gelten weiter. Datenbank, WebView2-Profile und Sicherungen bleiben unter dem Benutzerprofil in .ccu-fleet.

## Veröffentlichung

1. Im bestehenden GitHub-Ordner auf main mit git status prüfen, ob lokale Änderungen vorliegen. Diese vorher sichern. Den Inhalt des Quellarchivs einschließlich .github direkt im Projektordner einspielen. Der Ordner .git bleibt bestehen.
2. DEPLOY.cmd starten. Vor J die Version 0.5.0-beta.4.2 und Shallie-ctrl/CCU-Fleet-Planner kontrollieren. GitHub Actions baut den Launcher neu, testet und veröffentlicht nach Erfolg das Win64-Paket, Manifest und SHA-256 als Vorabrelease. UPDATE-TEST.cmd ist für eine spätere separate 4.3 vorgesehen.
3. Die installierte Beta 4 oder 4.1 in ihrem gewählten Ordner belassen. Vorher eine Sicherung anlegen. Galaxy, Wunschziele, Einstellungen und eine gespeicherte Kette für den Vergleich notieren. Automatische Suche, Download, Installation sowie Beta-Kanal aktivieren, Gaming-Modus ausschalten, aus der Shopansicht zurückkehren.
4. Zum Test den Planer geöffnet lassen. Die alte Beta 4 prüft beim Start und stündlich. Eine manuelle Suche allein startet dort keine zeitgesteuerte Installation. Nach automatischem Download sind zwei Minuten Verzögerung vorgesehen. Die Installation kann bei laufendem Datenabgleich oder einer Verschiebung warten.
5. Meldung, Download, Neustart und Version prüfen. In den Einstellungen den letzten Neustart und Pfad sowie Hangar, Wunschflotte, Ketten und Händlerprofile kontrollieren. Das Ergebnis getrennt von den automatischen Tests festhalten. Bei Problemen updates.log und update-journal.json im Profil aufbewahren. Vorversion und Sicherungen behalten.

## Entwicklung und Prüfumfang

Beta 4.2 ändert engine.py, strategies.py, planner.py, ui.html, test_strategies.py, test_ui.cjs, check_catalog_ui.py, check_upgrade.py, deploy.py, VERSION, Liesmich.txt, README.md und CHANGELOG.md. Das Datenbankschema bleibt erhalten. Der nächste Schritt ist die Kontrolle des automatischen Windows-Updates und der Strategien mit Ironclad und Liberator. Frühere Tests der Beta 4 bleiben enthalten.

- market.py, planner.py, browse.py und ui.html enthalten Händlerabfrage, Kursabruf und Quellvergleich. Ein Bestellbutton allein belegt keinen Lagerbestand. Der Preisabstand vergleicht den sichtbaren Drittanbieterpreis mit dem geschätzten günstigsten zulässigen RSI-Bruttoangebot. Ein alter Cache wird vom Vergleich ausgeschlossen. Preise aus Drittanbieterangeboten ändern keine CCU-Werte.
- Quellen sind app.openhangar.space, www.mmopixel.com, api.star-citizen.wiki und die EZB unter www.ecb.europa.eu/stats/eurofxref/. Der mitgelieferte Offlinekurs vom 18.12.2026 beträgt 1,0704 USD pro EUR. DATENPRUEFUNG.md beschreibt nur den gebündelten Datenstand. Die Wiki-Werte erscheinen nach einem vollständigen Abruf. Bei abweichenden Quellen erfolgt keine automatische Korrektur des Bestands.
- updater.py und apply_release.py prüfen die Testkopie und vergleichen persönliche Daten. Bei erfolgreichem Neustart erscheint eine Bestätigung in den Einstellungen. Bei einem Rückfall auf die alte Beta 4 ist der Bericht last-update.json nur im Profil sichtbar.
- VERSION, deploy.py, public.txt, .github/workflows/windows.yml und die Benutzerhinweise wurden aktualisiert. check_upgrade.py prüft Ordnerwechsel, Abbruch, Rückkehr und Datenerhalt mit zwei lokalen Win64-Paketen im temporären Verzeichnis. Auf Windows verwendet dieser Test die eingebettete Laufzeit. Der Workflow lädt dafür das veröffentlichte Beta-4-Paket und prüft dessen GitHub-Prüfsumme.
- Unter Linux bestanden 83 Python-Tests einschließlich test_prices.py und test_delivery.py, der Node-Test test_ui.cjs und das Dateiaudit. Die Paketprüfung nutzt den bisherigen Launcher und den lokalen Python-Interpreter. Der Chromium-Test check_catalog_ui.py mit simulierten Händlerantworten und der Windows-Build stehen auf GitHub aus.

## Noch offen

Echter automatischer Wechsel vom laufenden Windows-Programm aus, Wiederherstellung nach Stromausfall, Endpreise mit kontobezogenen Steuern und Gebühren, direkte RSI-Kaufbestätigung, vollständige LIVE-Prüfung aller Modelle, fehlende Bilder und maximale Kistengrößen. Händler können ihre Seiten verändern. Bei unklarer Zuordnung bleibt der Preis unbekannt. Die vollständige Kontoverwaltung, mehrseitiger Hangar- und Buyback-Import, Google-Anmeldung, Warenkorb und Kaufübernahme bleiben Folgeaufgaben. Keine automatischen Käufe.
