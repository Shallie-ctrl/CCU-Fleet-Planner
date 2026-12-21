# CCU Fleet Planner by CLIN

Entwicklungsstand 0.5.0-beta.4 vom 21.12.2026. Grundlage sind das geprüfte Win64-Paket 0.5.0-beta.3.1 und die vorliegenden Projekt- und CI-Dateien. Der aktuelle Stand von main konnte hier nicht direkt abgeglichen werden. Das manuell gepackte Testarchiv enthält den vorhandenen Launcher aus 3.1. GitHub Actions kompiliert ihn aus den mitgelieferten Quellen neu.

## Installation und Datenerhalt

Anleitung in Liesmich.txt. Der Planer benötigt Windows x64 und für den integrierten Browser WebView2. Der Installationsordner ist vom Profil getrennt. Die Installation prüft eine Kopie der Datenbank, sichert eine bestehende Version neben dem Programmordner und merkt sich den Pfad in installation.json. Deinstallation lässt das Profil einschließlich lokaler Browserdaten und Sicherungen bestehen. Vor Weitergabe des PCs bei den Händlern abmelden. Persönliche Dateien gehören nicht in das Repository.

## Veröffentlichung und Update-Test

1. Den Inhalt des GitHub-Quellarchivs einschließlich .github im bestehenden sauberen Repository Shallie-ctrl/CCU-Fleet-Planner auf main einspielen. Lokale Änderungen vorher sichern. Den Ordner .git behalten. Git für Windows und die angemeldete GitHub CLI werden benötigt.
2. DEPLOY.cmd starten. J bestätigt die öffentliche Veröffentlichung. Die Dateiliste begrenzt den Upload. Windows Actions baut, prüft und veröffentlicht bei Erfolg ein Vorabrelease mit ZIP, SHA-256 und Manifest. Den Erfolg in Actions und Releases prüfen.
3. Die veröffentlichte Beta 4 installieren. Einen eigenen Ordner mit Leerzeichen wählen. Nach Start die alte Wunschflotte, manuelles Schiff, Versicherung, Ketten und Taskleistensymbol prüfen. In den Einstellungen Beta-Updates und automatische Suche, Download und Installation aktivieren. Gaming-Modus ausschalten, zum Planer zurückkehren.
4. Erst dann im Quellordner UPDATE-TEST.cmd ausführen. J veröffentlicht 0.5.0-beta.4.1. Den installierten Planer geöffnet lassen. Meldung, Download, Neustart, Versionsanzeige, Installationspfad und Daten kontrollieren. Für den Nachweis die Ergebnisse dokumentieren. Eine manuelle Neuinstallation gilt nicht als automatischer Update-Test.

## Änderungen und Prüfstand

- Installieren.cmd, setup.ps1, uninstall.ps1, updater.py, version_info.py, apply_release.py und check_install.py betreffen Installation, Sicherung und Updatepfad.
- desktop.ps1, ui.html und planner.py betreffen Browser, Fenster, Hangar, Euro-Rechner und Meldungen. engine.py prüft die Flottenplanung. browse.py und catalog_audit.py prüfen den Katalog. python catalog_audit.py erzeugt DATENPRUEFUNG.md aus dem Offlinebestand.
- VERSION, deploy.py, DEPLOY.cmd, delivery.py, public.txt, package.txt und .github/workflows/windows.yml bilden den Auslieferungsstand. test_four.py, test_delivery.py, test_ui.cjs und check_catalog_ui.py enthalten die Tests und bisherigen CI-Korrekturen.
- Lokal unter Linux geprüft mit python -m unittest, node test_ui.cjs, python deploy.py --audit, python build_manifest.py und python pack_release.py. Der Node-Test nutzt ein simuliertes Dokument mit echtem Backend und Neustart. Das Paket wird erneut entpackt und dreimal mit einem isolierten Profil gestartet.
- Bei Paketübergabe stehen GitHub-Veröffentlichung, echte Windows-Installation, Chromium-Test, WebView2-Anmeldung, Taskleistensymbol, Deinstallation und Update mit Neustart noch aus. Nächster Schritt ist der Windows-Test mit einer Sicherung des bisherigen Profils.

## Offene Entwicklung

Die drei Masterprompts bleiben verbindlich. Offen sind insbesondere die Prüfung aller technischen Angaben gegen aktuelle Spielstände, fehlende Bilder, vollständige seitenübergreifende Hangar- und Buyback-Synchronisierung, zentrale Sitzungsverwaltung, Google-Anmeldung je nach Anbieter, vollständiger Händlerpreisabgleich, gemeinsamer Warenkorb und bestätigte Kaufübernahme. Käufe erfolgen nur durch den Nutzer beim Anbieter. Externe Anmeldungen werden nicht automatisch in WebView2 übertragen. Ein gesonderter Test für Abbruch während eines Updates und die Wiederherstellung nach Stromausfall fehlt. Weitere Vereinheitlichung von Dialogen und Kettenansicht steht aus.
