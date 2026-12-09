# Jeux de donnees EcoPCC-Bench

Genere par `src/make_docs.py`. Les fichiers de donnees ne sont pas dans le depot (voir README).

## Contenus statiques (une frame par contenu)

| Contenu | Famille | Bits | Points | Codecs mesures | Origine et traitement | Normales (pour D2) |
|---|---|---|---|---|---|---|
| arco_10 | scan 10 bits | 10 | 1 060 489 | draco  gpcc  vpcc | Version 10 bits de arco_12 (meme transformation) | normales du fichier  moyennees |
| arco_12 | natif 12/13 bits | 12 | 1 481 746 | draco  gpcc | Arco_Valentino_Dense_vox12.ply (CTC MPEG) ; provenance et licence : a completer | normales du fichier |
| basketball_11 | Owlii (corps) | 11 | 2 925 514 | draco  gpcc  vpcc | Owlii  frame 200 (vox11) | normales fournies dans le fichier |
| dancer_11 | Owlii (corps) | 11 | 2 592 758 | draco  gpcc  vpcc | Owlii  frame 1 (vox11) | normales fournies dans le fichier |
| facade_10 | scan 10 bits | 10 | 889 698 | draco  gpcc  vpcc | Version 10 bits de facade_12 (meme transformation) | normales du fichier  moyennees |
| facade_12 | natif 12/13 bits | 12 | 1 596 085 | draco  gpcc | Facade_00009_vox12.ply (CTC MPEG) ; provenance et licence : a completer | normales du fichier |
| house_10 | scan 10 bits | 10 | 1 724 175 | draco  gpcc  vpcc | Version 10 bits de house_12 (meme transformation que shiva_10) | normales du fichier  moyennees |
| house_12 | natif 12/13 bits | 12 | 4 848 745 | draco  gpcc | House_without_roof_00057_vox12.ply (CTC MPEG) ; provenance et licence : a completer | normales du fichier |
| longdress_1300 | 8i (corps) | 10 | 857 966 | draco  gpcc  vpcc | 8iVFB v2  frame 1300 (frame des CTC G-PCC) | Open3D k=16 |
| loot_1200 | 8i (corps) | 10 | 805 285 | draco  gpcc  vpcc | 8iVFB v2  frame 1200 | Open3D k=16 |
| redandblack_1550 | 8i (corps) | 10 | 757 691 | draco  gpcc  vpcc | 8iVFB v2  frame 1550 | Open3D k=16 |
| shiva_10 | scan 10 bits | 10 | 900 331 | draco  gpcc  vpcc | Version 10 bits de shiva_12 (coordonnees // 4  doublons fusionnes  couleur et normales moyennees) | normales du fichier  moyennees |
| shiva_12 | natif 12/13 bits | 12 | 1 009 132 | draco  gpcc | Shiva_00035_vox12.ply (contenu statique des CTC MPEG) ; provenance et licence : a completer | normales du fichier |
| soldier_0690 | 8i (corps) | 10 | 1 089 091 | draco  gpcc  vpcc | 8iVFB v2  frame 690 | ancien projet (normales fournies)  verifiees ordre identique |
| unicorn_10 | scan 10 bits | 10 | 1 589 495 | draco  gpcc  vpcc | Version 10 bits de unicorn_13 (coordonnees // 8) | normales du fichier  moyennees |
| unicorn_13 | natif 12/13 bits | 13 | 1 995 189 | draco  gpcc | ULB_Unicorn_vox13_n.ply (CTC MPEG) ; provenance et licence : a completer | normales du fichier |

## Sequences dynamiques (16 frames consecutives, 10 bits)

| Sequence | Frames | Points (total) | Points par frame | Normales |
|---|---|---|---|---|
| longdress | 1051 a 1066 | 12 717 469 | 794 841 | Open3D k=16 |
| loot | 1000 a 1015 | 12 474 568 | 779 660 | Open3D k=16 |
| redandblack | 1450 a 1465 | 11 269 803 | 704 362 | Open3D k=16 |
| soldier | 536 a 551 | 16 971 837 | 1 060 739 | Open3D k=16 |

## Licences et citations

- **8iVFB v2** (Longdress, Loot, Redandblack, Soldier) : voir `License.pdf` et `CiteThis.pdf` fournis avec l'archive.
- **Owlii** (Basketball player, Dancer) : licence non commerciale ; citer Y. Xu, Y. Lu et Z. Wen, "Owlii Dynamic human mesh sequence dataset", ISO/IEC JTC1/SC29/WG11 m41658, 120e reunion MPEG, Macao, octobre 2017 (voir `CiteThis.pdf`).
- **Scans des CTC MPEG** (Shiva, Facade, Arco, Unicorn, House) : provenance et licence a completer.
