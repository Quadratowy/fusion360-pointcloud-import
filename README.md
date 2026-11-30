# PointCloudImport – Fusion 360 add-in

Autor / Author: **Quadrat**

🇵🇱 Add-in do Autodesk Fusion 360, który importuje chmury punktów **.ply** (np. ze skanera LiDAR lub skanera 3D) do inżynierii odwrotnej.
🇬🇧 An Autodesk Fusion 360 add-in that imports **.ply** point clouds (e.g. from a LiDAR or 3D scanner) for reverse engineering.

![screenshot](docs/screenshot.png)

## Funkcje / Features

- PLY ASCII oraz binarne (little/big endian) / ASCII and binary PLY (little/big endian)
- Szybki podgląd nawet milionów punktów, z kolorami z pliku / Fast display of millions of points, with per-point colors
- Wybór jednostek (mm / cm / m / in) i osi pionowej (Z lub Y) / Unit (mm / cm / m / in) and up-axis (Z or Y) selection
- Wyśrodkowanie chmury, podłoga na Z=0 / Center the cloud, floor at Z=0
- Opcjonalne punkty szkicu do przyciągania / Optional sketch points for snapping
- Import siatki (Mesh Body), jeśli plik zawiera ściany / Mesh Body import when the file contains faces
- Interfejs po polsku i angielsku (Auto / Polski / English) / Polish and English UI (Auto / Polski / English)
- Chmury wczytują się ponownie po otwarciu projektu / Clouds reload automatically when the design is reopened

## Instalacja / Installation

1. Pobierz najnowszy `PointCloudImport.zip` z zakładki **Releases** i rozpakuj go.
   Download the latest `PointCloudImport.zip` from **Releases** and unzip it.
2. W Fusion 360 otwórz **Utilities → Add-Ins → Scripts and Add-Ins** (Shift+S).
   In Fusion 360 open **Utilities → Add-Ins → Scripts and Add-Ins** (Shift+S).
3. Na zakładce *Add-Ins* kliknij **+**, wskaż folder `PointCloudImport`, kliknij **Run** i zaznacz *Run on Startup*.
   On the *Add-Ins* tab click **+**, select the `PointCloudImport` folder, click **Run** and tick *Run on Startup*.
4. Narzędzie znajdziesz w **Design → Insert → Importuj chmurę punktów (.ply)**.
   The tool is in **Design → Insert → Importuj chmurę punktów (.ply)**.

## Wskazówki / Tips

- Chmura punktów jest tylko grafiką podglądową: nie da się jej zaznaczyć. Do przyciągania użyj opcji punktów szkicu (najlepiej 1–5 tys. punktów).
  The point cloud is display-only and cannot be selected. For snapping, use the sketch-points option (1–5k points works best).
- Najwygodniejsza jest praca na siatce: **Mesh → Create Mesh Section Sketch**.
  Working on a mesh is most convenient: **Mesh → Create Mesh Section Sketch**.
- Nie przenoś pliku `.ply` po imporcie, bo add-in wczytuje go z tej samej ścieżki przy otwieraniu projektu.
  Don't move the `.ply` file after importing: the add-in reloads it from the same path when the design opens.

## Licencja / License

Projekt jest udostępniony na licencji **GNU GPL v3.0**: możesz go używać za darmo, zmieniać i rozpowszechniać, ale zmienione wersje też muszą być udostępnione na GPL-3.0 z kodem źródłowym. Szczegóły w pliku [LICENSE](LICENSE).

This project is licensed under the **GNU GPL v3.0**: you may use, modify and share it freely, but modified versions must also be released under GPL-3.0 with source code. See [LICENSE](LICENSE).
