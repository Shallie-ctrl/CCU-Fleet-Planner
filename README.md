# CCU Fleet Planner by CLIN

0.5.0-beta.4.3 · 21.12.2026 · Vorabversion für den Update-Test

## 0.5.0-beta.4.3 · CLIN Fleet Connector (Testversion)

- „Mein Hangar“ öffnet den externen RSI-Hangar zur Anmeldung. Die Browser-Sitzung bleibt im Browser. Native Messaging überträgt freigegebene Einträge lokal an die installierte Windows-App. Die Anzeige unterscheidet Aktivierung, letzten Browserkontakt und Übernahme.
- Die bisherige Hintergrundabfrage und die Schnittstelle auf Port 47861 entfallen. Entferne die alte Erweiterung vor dem Test. Auch in der eingebetteten Ansicht startet die Prüfung nur auf Klick.
- Neue Einträge bleiben geschützt. Änderungen werden markiert, fehlende Einträge bleiben erhalten. Lokale Profilnamen trennen neue Connector-Bestände. Manuelle und ältere Einträge bleiben gemeinsam sichtbar.
- Testpaket ohne Store-Veröffentlichung oder Signatur. Keine offizielle RSI-Kontoverknüpfung. Die tatsächliche Seitenerkennung und Zulässigkeit bei RSI sind offen. Keine automatische Komplettabfrage.

### Einrichtung und Grenzen

1. Im installierten Planer „Mein Hangar“ und „Erweiterungsordner“ öffnen. Nur den installierten Ordner verwenden. Chrome und Edge laden HangarImport als entpackte Erweiterung im Entwicklermodus. Firefox ab 140 lädt die manifest.json unter about:debugging temporär bis zum Browserneustart. Nach einem Programmupdate die Erweiterung neu laden. Eine reguläre Verteilung erfordert weitere Store- und Signaturschritte.
2. Ein lokales Profil wählen, etwa main. „RSI-Konto verbinden“ registriert den lokalen Empfänger erneut und öffnet den Standardbrowser. Über die Erweiterung lässt sich der lokale Kontakt prüfen. Weder der Profilname noch der Kontakt bestätigen die RSI-Identität. Vor jedem Wechsel das richtige lokale Profil wählen. Inaktive Connector-Einträge sind in der Sicherung enthalten und werden nicht verplant.
3. Vor einem echten Einsatz die Erlaubnis von RSI klären. Die Bedingungen unter https://robertsspaceindustries.com/en/tos/ schränken automatisierte Verfahren ein. Ein Benutzerklick belegt keine Genehmigung. Für einen reinen Verbindungstest genügt der Kontakt ohne Übertragung. Die automatisierten Tests verwenden künstliche Daten.
4. Zum Import Titel in der sichtbaren Liste markieren. Die Erweiterung prüft die zugehörigen sichtbaren Einträge auf der aktuellen Seite. Nur eindeutig erkannte Zeilen auswählen. Ohne angezeigte Pledge-ID eine eindeutige, dauerhaft gleiche lokale Kennung je Exemplar verwenden. Unterschiedliche Kennungen werden als unterschiedliche Exemplare behandelt. Die Vorschau warnt bei ähnlichem Bestand. Keine automatische Zusammenführung mit manuellen Einträgen. Im Zweifel verwerfen.
5. Die Auswahl im Planer bestätigen. Jede Seite einzeln bearbeiten. Wiederholung mit gleicher Kennung darf keinen zweiten Eintrag erzeugen. Bei geänderten Angaben die Markierung prüfen und bei Bedarf den Eintrag selbst bearbeiten. Keine automatische Paketauflösung, Kaufpreisermittlung, Garantie für Rückkauf oder Übernahme von Store Credit. Kein automatischer Seitenwechsel.
6. „Trennen“ verwirft die offene Vorschau und sperrt den Empfang. Die Browser-Anmeldung und die übernommenen Daten bleiben bestehen. Die Deinstallation entfernt die zugehörigen Host-Registrierungen. Das Add-on separat im Browser entfernen.

### Technik und Abnahme

connector.py verarbeitet Nachrichten der Version 1 bis 200 kB und maximal 100 Positionen. Der Launcher unterscheidet Chromium-Ursprung und Firefox-Kennung vom Tray-Start. Die Manifeste werden im lokalen Benutzerprofil erzeugt und unter HKCU registriert. Keine dauerhaften Hostrechte, Cookies oder Zugangsdaten im Nachrichtenformat. Änderungen an der Erweiterungs-ID müssen in Manifest, Launcher und Host gemeinsam erfolgen. Die Chrome-ID gilt für den mitgelieferten öffentlichen Entwicklungsschlüssel. Store-IDs vor Veröffentlichung prüfen.

Der Eingang und die lokale Freigabe liegen unter connector43 in der vorhandenen SQLite-Tabelle kv. Profilwechsel und Übernahme verwenden Transaktionen und die Versionsprüfung des Planers. Importierte Sicherungen trennen den Connector. Die Profilzuordnung ist lokal und kein Zugriffsschutz gegen andere Benutzer desselben Windows-Kontos.

Geändert wurden HangarImport, launcher.c, connector.py, planner.py, ui.html, desktop.ps1, setup.ps1, uninstall.ps1, Versions- und Paketlisten, Deploy-Hinweise, Dokumentation und Tests. test_connector.py und test_scan.cjs prüfen synthetische Nachrichten und Auswahl. check_install.py testet im Windows-Build beide Launcher-Aufrufe über Pipes im isolierten Profil. Noch separat testen müssen wir Registrierung, Browserstart, reale Seiten, Update, Neuinstallation und Deinstallation unter Windows. Ein erfolgreicher Build ersetzt diese Tests nicht.

## 0.5.0-beta.4.2 · Vier Wege zur Wunschflotte

- **Sofortkauf** berücksichtigt freigegebenen Besitz und eine Stunde gültige eigene Bestätigungen mit Stückzahl. Die Schätzung aus dem Shopstand bleibt separat.
- **Geduldig sammeln** zeigt Warbond-Kandidaten und fehlende Angebote. Eine offene Verbindung wird als Wertdifferenz berechnet. Für unbelegte Lücken ab 1.000 USD Zielwert oder ohne Verkaufshistorie wird keine Sammelverbindung ergänzt.
- **Maximales Sparpotenzial** ergänzt früher erfasste Warbond-CCUs bei unverändertem Standardwert. Der frühere Schiffspreis zählt nicht als CCU. Angebote verschiedener Tage müssen nie gleichzeitig verfügbar sein.
- **Theoretische Planung** verwendet Referenzwerte, freigegebenen Bestand und manuelle Angebote auch ohne aktivierte Shop-Schätzungen. Ein angenommener LTI-Start setzt ein Modell mit LTI-Hinweis voraus. Versicherung und Kaufbarkeit bleiben unbestätigt. Standard-Zwischenstufen ohne Preisvorteil werden weggelassen. Eigene CCUs können über angenommene Zwischenstufen angeschlossen werden.

Bei fehlender Shopkette erscheint die Alternative direkt unter Wunschflotte. Jede Strategie plant alle Ziele gemeinsam. Die Summen sind Alternativen und dürfen nicht addiert werden. Historische und theoretische Schritte bleiben aus der aktuellen Einkaufsliste und den Kaufbestätigungen heraus. Die CCU-Fähigkeit und den Endpreis bei RSI prüfen.

Grundlage ist das GitHub-Quellpaket der Beta 4.1. Ein direkter Abgleich mit dem aktuellen main war in der Entwicklungsumgebung nicht möglich. Die drei Masterprompts gelten weiter. Datenbank, WebView2-Profile und Sicherungen bleiben unter dem Benutzerprofil in .ccu-fleet.

## Veröffentlichung

1. Im bestehenden GitHub-Ordner auf main mit git status prüfen, ob lokale Änderungen vorliegen. Diese vorher sichern. Den Inhalt des Quellarchivs einschließlich .github direkt im Projektordner einspielen. Der Ordner .git bleibt bestehen.
2. DEPLOY.cmd starten. Vor J die Version 0.5.0-beta.4.3 und Shallie-ctrl/CCU-Fleet-Planner kontrollieren. GitHub Actions baut den Launcher neu, testet und veröffentlicht nach Erfolg das Win64-Paket, Manifest und SHA-256 als Vorabrelease. UPDATE-TEST.cmd ist für eine spätere separate 4.4 vorgesehen.
3. Die installierte Beta 4, 4.1 oder 4.2 in ihrem gewählten Ordner belassen. Vorher eine Sicherung anlegen. Galaxy, Wunschziele, Einstellungen und eine gespeicherte Kette für den Vergleich notieren. Automatische Suche, Download, Installation sowie Beta-Kanal aktivieren, Gaming-Modus ausschalten, aus der Shopansicht zurückkehren.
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
