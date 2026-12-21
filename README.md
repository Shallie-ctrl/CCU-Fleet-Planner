# CCU Fleet Planner by CLIN

Inoffizieller Flottenplaner für Windows 11 x64. Angebote und Versicherungen vor jedem Kauf selbst prüfen. Funktionen und Grenzen stehen in Liesmich.txt.

## Installation

Unter [Releases](https://github.com/Shallie-ctrl/CCU-Fleet-Planner/releases) das Win64-ZIP herunterladen, Prüfsumme mit Get-FileHash vergleichen und vollständig in einen neuen Ordner entpacken. Alte Instanz im Tray beenden. Installieren.cmd prüft das Paket, testet mit einer Datenbankkopie und installiert im Benutzerprofil unter %LOCALAPPDATA%\CCU Fleet Planner. Der portable Start über FleetPlanner.exe verwendet dieselbe persönliche Datenbank. Beta-Test.cmd verwendet ein eigenes Testprofil. Nur die installierte Version kann sich selbst ersetzen.

## Updates

Einstellungen → Programmupdates → Beta-Versionen berücksichtigen. Neue Betaprofile verwenden den Beta-Kanal. Vorhandene Einstellungen haben Vorrang. Beim Start und stündlich erfolgt die Suche. Eine manuelle Prüfung bietet die Installation per Klick an. Automatisches Installieren wartet nach dem Download zwei Minuten. Verschieben oder Gaming-Modus blockiert den Wechsel. Für den ersten automatischen Test bitte alle Eingaben abschließen. Während des Tests keine Händlerseite öffnen.

Der Installer prüft SHA-256, Dateiliste, x64, Versionsnummer und Backend. Der separate Prozess sichert SQLite vor dem Wechsel, testet eine Kopie und wartet auf die Bereitschaft der Oberfläche. Bei fehlgeschlagenem Start versucht er die Rückkehr zur vorherigen Version. Keine neue Datenbankmigration in 3.1 oder 3.2. Bei Stromausfall oder offenem update-journal.json das Programm schließen und Profil samt Backups sichern. Keine automatische Reparatur eines unterbrochenen Wechsels. Fehler unter %USERPROFILE%\.ccu-fleet in updates.log und desktop.log prüfen. Keine privaten Protokolle veröffentlichen.

## Veröffentlichung

Im vorbereiteten main-Repository DEPLOY.cmd starten. Git und eine angemeldete GitHub CLI werden benötigt. Nur die in public.txt aufgeführten Dateien werden aufgenommen. Neue Quellen bewusst ergänzen, Programmdateien zusätzlich in package.txt aufnehmen. Jeder Push nach main startet den Windows-Build und bei Erfolg die Veröffentlichung. Keine Arbeitsstände nach main pushen. Bei Buildfehlern unter Actions prüfen, fehlerhaften Entwurf vor neuem Versuch prüfen. Tags niemals überschreiben. Für Folgeversionen VERSION und CHANGELOG.md ändern. UPDATE-TEST.cmd ist einmalig für den Übergang von Beta 3.1 auf Beta 3.2 vorgesehen.

## Datenschutz und Rechte

Datenbank, Sicherungen und WebView-Profile bleiben lokal. GitHub erhält Update-Anfragen, NuGet liefert WebView2-Komponenten. Katalog, Kurse, Händler und Bilder nutzen externe Dienste einschließlich OpenHangar, RSI und MMOPIXEL. Beim Aufruf sehen diese Dienste die IP-Adresse. Das Projekt ist unabhängig von Cloud Imperium Games. Marken und externe Daten gehören den jeweiligen Rechteinhabern. Python-Lizenz und Laufzeithinweise siehe runtime/LICENSE.txt. Für den Projektcode wurde keine freie Lizenz festgelegt. Die Pakete sind nicht separat signiert.
