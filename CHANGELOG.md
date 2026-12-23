## Beta 4.6 – Gutschein-Vorschau

- MMOPIXEL: öffentliche Gutscheincode-Hinweise erkennen und im Radar sowie bei Produktpreisen als ungeprüfte Rechenbeispiele anzeigen. Keine Änderung der bestätigten Preise oder CCU-Optimierung. Live- und Windows-Prüfung ausstehend.

## 0.5.0-beta.4.4 · Windows-Update und Diagnose

- Bei blockiertem Installationsordner wartet der Updater je Ordnerwechsel bis zu 30 Sekunden. Auch ein Abbruch vor dem ersten Umbenennen sperrt automatische Wiederholungen dieser Version. Nach Freigabe ist ein manueller Versuch möglich.
- Ein Fehlerfenster nennt den Grund. Das Updateprotokoll lässt sich in den Einstellungen öffnen. Diagnose.cmd zeigt Paketstatus und letzte Meldungen ohne zweiten Webserver.
- Neue fehlgeschlagene Versuche räumen ihre eigene ungenutzte Bereitstellung auf. Vorhandene Sicherungen und fremde Ordner bleiben unangetastet.
- Versionshinweise sind gegliedert. Für laufende Downloads gibt es einen Fortschrittsbalken.
- Unbekannte Hangarimporte erscheinen unter „Prüfen“. Sie bleiben erhalten und zählen nicht als Schiffe. Bei fehlenden XML-Kursen versucht der Planer zusätzlich den CSV-Dienst der EZB.

## 0.5.0-beta.4.3 · CLIN Fleet Connector (Testversion)

- „Mein Hangar“ öffnet den externen RSI-Hangar zur Anmeldung. Die Browser-Sitzung bleibt im Browser. Native Messaging überträgt freigegebene Einträge lokal an die installierte Windows-App. Die Anzeige unterscheidet Aktivierung, letzten Browserkontakt und Übernahme.
- Die bisherige Hintergrundabfrage und die Schnittstelle auf Port 47861 entfallen. Entferne die alte Erweiterung vor dem Test. Auch in der eingebetteten Ansicht startet die Prüfung nur auf Klick.
- Neue Einträge bleiben geschützt. Änderungen werden markiert, fehlende Einträge bleiben erhalten. Lokale Profilnamen trennen neue Connector-Bestände. Manuelle und ältere Einträge bleiben gemeinsam sichtbar.
- Testpaket ohne Store-Veröffentlichung oder Signatur. Keine offizielle RSI-Kontoverknüpfung. Die tatsächliche Seitenerkennung und Zulässigkeit bei RSI sind offen. Keine automatische Komplettabfrage.

## 0.5.0-beta.4.2 · Vier Wege zur Wunschflotte

- **Sofortkauf** berücksichtigt freigegebenen Besitz und eine Stunde gültige eigene Bestätigungen mit Stückzahl. Die Schätzung aus dem Shopstand bleibt separat.
- **Geduldig sammeln** zeigt Warbond-Kandidaten und fehlende Angebote. Eine offene Verbindung wird als Wertdifferenz berechnet. Für unbelegte Lücken ab 1.000 USD Zielwert oder ohne Verkaufshistorie wird keine Sammelverbindung ergänzt.
- **Maximales Sparpotenzial** ergänzt früher erfasste Warbond-CCUs bei unverändertem Standardwert. Der frühere Schiffspreis zählt nicht als CCU. Angebote verschiedener Tage müssen nie gleichzeitig verfügbar sein.
- **Theoretische Planung** verwendet Referenzwerte, freigegebenen Bestand und manuelle Angebote auch ohne aktivierte Shop-Schätzungen. Ein angenommener LTI-Start setzt ein Modell mit LTI-Hinweis voraus. Versicherung und Kaufbarkeit bleiben unbestätigt. Standard-Zwischenstufen ohne Preisvorteil werden weggelassen. Eigene CCUs können über angenommene Zwischenstufen angeschlossen werden.

Bei fehlender Shopkette erscheint die Alternative direkt unter Wunschflotte. Jede Strategie plant alle Ziele gemeinsam. Die Summen sind Alternativen und dürfen nicht addiert werden. Historische und theoretische Schritte bleiben aus der aktuellen Einkaufsliste und den Kaufbestätigungen heraus. Die CCU-Fähigkeit und den Endpreis bei RSI prüfen.

## 0.5.0-beta.4.1 · Preise und Updateprüfung

- Die Detailansicht und der Vergleich fragen MMOPIXEL beim Öffnen ab. Sie zeigen erkannte Einzelangebote mit Originalwährung, Versicherungsangabe, Abrufzeit und Verfügbarkeit. Bei einem Ausfall wird ein zuvor gespeicherter Stand separat gekennzeichnet.
- RSI-Angebote stammen aus dem Open-Hangar-Katalog. Warbond, Einschränkungen, Referenzwert und geschätzter Bruttopreis werden getrennt angezeigt. Ein Preisabstand in Euro und Prozent setzt aktuelle Vergleichsdaten voraus. Unterschiedliche Versicherungen, Steuern und Gebühren können das Ergebnis ändern.
- Der EZB-Abruf liest XML unabhängig von der Attributreihenfolge und versucht bei Fehlern die 90-Tage-Datei. Veraltete Kurse sind gekennzeichnet.
- Beim Aktualisieren werden eindeutige Modellnamen mit technischen Wiki-Daten abgeglichen. Der Quellenvergleich trennt Betten und medizinische Betten. Die größte Kiste bleibt ohne Nachweis offen.
- Der Updateprozess vergleicht Profildaten vor dem Versionswechsel und protokolliert den bestätigten Neustart oder die Rückkehr zur vorherigen Version. Die Testberechnung speichert keinen leeren Hangar mehr in der Prüfkopie.

Diese Beta benötigt noch den Praxistest des automatischen Windows-Updates. Vorher sichern. Händlerpreise und endgültige Kaufbedingungen im Shop bestätigen.
