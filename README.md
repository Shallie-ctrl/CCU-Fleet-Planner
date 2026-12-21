# CCU Fleet Planner by CLIN

0.5.0-beta.4.4 · 21.12.2026 · Vorabversion für den Update-Test

## 0.5.0-beta.4.4 · Windows-Update und Diagnose

- Bei blockiertem Installationsordner wartet der Updater je Ordnerwechsel bis zu 30 Sekunden. Auch ein Abbruch vor dem ersten Umbenennen sperrt automatische Wiederholungen dieser Version. Nach Freigabe ist ein manueller Versuch möglich.
- Ein Fehlerfenster nennt den Grund. Das Updateprotokoll lässt sich in den Einstellungen öffnen. Diagnose.cmd zeigt Paketstatus und letzte Meldungen ohne zweiten Webserver.
- Neue fehlgeschlagene Versuche räumen ihre eigene ungenutzte Bereitstellung auf. Vorhandene Sicherungen und fremde Ordner bleiben unangetastet.
- Versionshinweise sind gegliedert. Für laufende Downloads gibt es einen Fortschrittsbalken.
- Unbekannte Hangarimporte erscheinen unter „Prüfen“. Sie bleiben erhalten und zählen nicht als Schiffe. Bei fehlenden XML-Kursen versucht der Planer zusätzlich den CSV-Dienst der EZB.

### Direkt von Beta 4.2 auf 4.4

Die bisherige Version startet den Updatehelfer aus dem geprüften neuen Paket. Die Wartezeit und die Fehlersperre gelten deshalb schon beim direkten Wechsel. Die neue Prozess-ID wird erst bei späteren Updates von einer installierten 4.4 übergeben. Beim ersten Wechsel dient wie bisher das gemeinsame Windows-Ereignis als Startschutz.

Vor dem Test die alte Diagnosekonsole und Konsolen mit Arbeitsordner in der Installation schließen. Im installierten Planer die Datenbank sichern und den Beta-Kanal aktiv lassen. Wenn die automatische Installation deaktiviert wurde, nach dem Release unter Einstellungen die Suche starten, das Ziel 0.5.0-beta.4.4 prüfen und „Update installieren“ wählen. Vor dem automatischen Test die automatische Installation wieder einschalten. Eine manuelle Suche allein löst keinen zeitgesteuerten Wechsel aus. UPDATE-TEST.cmd ist für eine separate Folgeversion reserviert.

Nach dem Neustart Version und Installationspfad, Galaxy mit persönlichem Preis, Wunschflotte, Ketten und geschützte Einträge vergleichen. Wenn ein anderes Programm den Ordner dauerhaft hält, bleibt der Wechsel blockiert. Der Helfer beendet keine fremden Prozesse. Schließe das betreffende Programm und wähle die Installation manuell. Bei einem offenen Wiederherstellungsjournal keine Ordner umbenennen oder löschen. Das lokale Protokoll liegt unter %USERPROFILE%\.ccu-fleet\updates.log. Es kann persönliche Pfade enthalten.

### Entwicklungsstand

Die Änderungen betreffen apply_release.py und updater.py (Wartezeit, Sperrvermerk, Protokoll, sichere Rückkehr), launcher.c, planner.py, notifications.py und desktop.py (Arbeitsverzeichnisse und Beenden), Diagnose.cmd und diagnose.py (lokaler Bericht), delivery.py und ui.html (Meldungen, Versionshinweise und Importprüfung), market.py (Ersatzabruf), Tests, Paketlisten, Versionsangabe, Dokumentation und Deployment. Keine Änderung des SQLite-Schemas. Die Profilprüfung umfasst jetzt auch die Connector-Vorschau. Der automatische Aufräumschritt ist auf das in diesem Lauf neu angelegte, noch nicht aktivierte CCU-stage-Verzeichnis beschränkt. Ältere CCU-stage-Ordner, CCU-previous und Sicherungen bleiben erhalten.

Die Tests in test_update44.py verwenden isolierte Profile und simulierte Freigabefehler. Unter Windows kommt eine echte Verzeichnissperre per CreateFileW hinzu. GitHub Actions prüft das veröffentlichte 4.2-Paket gegen den Neubau. Erforderlich bleiben der echte Windows-Neustart mit Tray und WebView, ein gegebenenfalls dauerhaft sperrender Fremdprozess sowie der Live-Abruf des EZB-Kurses. Die Importprüfung ist ein Katalogabgleich. Sie löst keine unbekannten Pakete automatisch auf. Die laufende Installation schreibt Phasen ins Protokoll, der Prozentbalken gilt für den Download.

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
2. DEPLOY.cmd starten. Vor J die Version 0.5.0-beta.4.4 und Shallie-ctrl/CCU-Fleet-Planner kontrollieren. GitHub Actions baut den Launcher neu, testet und veröffentlicht nach Erfolg das Win64-Paket, Manifest und SHA-256 als Vorabrelease. UPDATE-TEST.cmd ist für eine spätere separate 4.5 vorgesehen.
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
