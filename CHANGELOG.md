## 0.5.0-beta.4 · Testfassung

- CI-Pfadtest: Erwartungswerte werden wie install_path() aufgelöst, damit Windows-Kurznamen und Langnamen gleich behandelt werden. Installationslogik unverändert.

- Installer-Hotfix: fehlende Autostart-Eigenschaft wird als deaktiviert behandelt; Registry-Abfrage und Entfernung sind auch ohne Eintrag möglich. Windows-Test steht aus.

- Installationsordner wählbar. Der Updater merkt sich den Pfad je Benutzer. Der Backend-Test beendet sich über eine Pipe, damit die bisherige letzte HTTP-Anfrage beim Beenden entfällt.
- Installationsdialog mit Verknüpfungen, Autostart und Deinstallation. Fenster und Verknüpfung verwenden das CLIN-Symbol.
- Der manuelle Hangareintrag hat eine eigene Referenzwertfunktion. Das Formular erhält den Fokus und funktioniert ohne Anmeldung.
- RSI und MMOPIXEL öffnen in getrennten, dauerhaften WebView2-Profilen. Die Sitzungslaufzeit bestimmt der Anbieter. Sichtbare Hangareinträge können nach Prüfung übernommen werden. Offene Shopansichten blockieren den Update-Start.
- Getrennte und gemeinsame Einkaufslisten mit Mengen und Zielzuordnung. Eine verbrauchte Galaxy kann nicht zugleich Endziel sein.
- USD/EUR-Rechner, zeitlich begrenzte Meldungspausen und durchsuchbarer Verlauf.
- Katalog mit Plausibilitätsprüfung und Hinweisen zu unbestätigten Angaben. Details in DATENPRUEFUNG.md.

Bitte vor dem Test sichern. Die Prüfung unter Windows und ein vollständiger automatischer Versionswechsel stehen bei Erstellung dieses Pakets noch aus.
