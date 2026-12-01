# PointCloudImport – Fusion 360 add-in

**[🇵🇱 Polski](#-polski) | [🇬🇧 English](#-english)**

Autor / Author: **Quadrat** · Licencja / License: **GPL-3.0**

![screenshot](docs/screenshot.png)

---

## 🇵🇱 Polski

Add-in do Autodesk Fusion 360, który importuje chmury punktów **.ply** (np. ze skanera LiDAR lub skanera 3D) do inżynierii odwrotnej.

### Funkcje

- Obsługa plików PLY w formacie ASCII oraz binarnym (little/big endian)
- Szybki podgląd nawet milionów punktów, z kolorami z pliku
- Wybór jednostek (mm / cm / m / in) i osi pionowej (Z lub Y)
- Wyśrodkowanie chmury, podłoga na Z=0
- Opcjonalne punkty szkicu do przyciągania
- Import siatki (Mesh Body), jeśli plik zawiera ściany
- Interfejs po polsku i angielsku (Auto / Polski / English)
- Każda chmura jest osobnym komponentem w drzewie: ukrywasz ją żarówką, usuwasz klawiszem Delete (w dokumentach Part Design zamiast komponentu jest szkic o nazwie chmury)
- Chmury wczytują się ponownie po otwarciu projektu

### Instalacja

1. Wejdź w zakładkę **Releases**, w sekcji **Assets** pobierz plik **`PointCloudImport.zip`** i rozpakuj go.
   ⚠️ Nie pobieraj „Source code (zip)” ani zielonego przycisku **Code → Download ZIP**, bo GitHub zmienia wtedy nazwę folderu i Fusion nie wczyta dodatku. Jeśli już tak pobrałeś, zmień nazwę rozpakowanego folderu na dokładnie `PointCloudImport`.
   folder trzeba umieścić w %appdata%\Autodesk\Autodesk Fusion 360\API\AddIns
3. W Fusion 360 otwórz **Utilities → Add-Ins → Scripts and Add-Ins** (Shift+S).
4. Na zakładce *Add-Ins* kliknij **+**, wskaż folder `PointCloudImport`, kliknij **Run** i zaznacz *Run on Startup*.
5. Narzędzie znajdziesz w **Design → Insert → Importuj chmurę punktów (.ply)**.

### Wskazówki

- Chmura punktów jest tylko grafiką podglądową, nie da się jej zaznaczyć. Do przyciągania użyj opcji punktów szkicu (najlepiej 1–5 tys. punktów).
- Najwygodniej pracuje się na siatce, np. przez **Mesh → Create Mesh Section Sketch**.
- Nie przenoś pliku `.ply` po imporcie, bo add-in wczytuje go z tej samej ścieżki przy otwieraniu projektu.
- Język zmienisz na dole okna importu (**Język / Language**). Okno przełączy się przy następnym otwarciu.

### Licencja

Projekt jest udostępniony na licencji **GNU GPL v3.0**. Możesz go używać za darmo, zmieniać i rozpowszechniać, ale zmienione wersje też muszą być udostępnione na licencji GPL-3.0 razem z kodem źródłowym. Szczegóły znajdziesz w pliku [LICENSE](LICENSE).

---

## 🇬🇧 English

An Autodesk Fusion 360 add-in that imports **.ply** point clouds (e.g. from a LiDAR or 3D scanner) for reverse engineering.

### Features

- Supports ASCII and binary PLY files (little/big endian)
- Fast display of even millions of points, with per-point colors from the file
- Unit selection (mm / cm / m / in) and up axis (Z or Y)
- Center the cloud, with the floor at Z=0
- Optional sketch points for snapping
- Mesh Body import when the file contains faces
- Polish and English user interface (Auto / Polski / English)
- Each cloud is a separate component in the browser: hide it with the eye icon, delete it with Delete (in Part Design documents a sketch named after the cloud is used instead of a component)
- Point clouds reload automatically when the design is reopened

### Installation

1. Go to **Releases**, download **`PointCloudImport.zip`** from the **Assets** section and unzip it.
   ⚠️ Don't use “Source code (zip)” or the green **Code → Download ZIP** button: GitHub renames the folder and Fusion won't load the add-in. If you already did, rename the unzipped folder to exactly `PointCloudImport`.
   folder neads to be pu in %appdata%\Autodesk\Autodesk Fusion 360\API\AddIns
3. In Fusion 360 open **Utilities → Add-Ins → Scripts and Add-Ins** (Shift+S).
4. On the *Add-Ins* tab click **+**, select the `PointCloudImport` folder, click **Run** and tick *Run on Startup*.
5. The tool is located in **Design → Insert → Import point cloud (.ply)**.

### Tips

- The point cloud is display-only and cannot be selected. For snapping, use the sketch points option (1–5k points works best).
- Working on a mesh is the most convenient, e.g. with **Mesh → Create Mesh Section Sketch**.
- Don't move the `.ply` file after importing, because the add-in reloads it from the same path when the design is opened.
- Change the language at the bottom of the import dialog (**Język / Language**). The dialog switches the next time it is opened.

### License

This project is licensed under the **GNU GPL v3.0**. You may use, modify and share it for free, but modified versions must also be released under GPL-3.0 together with their source code. See the [LICENSE](LICENSE) file for details.
