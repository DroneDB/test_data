# Drone video samples

The files of this folder are published works under their own open licences. The restrictions in the README of this repository do not apply to them.

The videos have no picture data: they keep the `moov` box and the flight data samples of the original (positions, attitude, captions, cover picture), and do not play. The names follow the names of the drone, because DroneDB pairs a video with its `.SRT` by name.

| Files | Source | Licence | Changes |
|---|---|---|---|
| `DJI_20250214223919_0002_T.MP4`, `.SRT` | Zenodo record 17311189 (Mavic 3T) | CC-BY-4.0 | video samples removed |
| `DJI_20250821121352_0001_V.MP4`, `_T.MP4`, `_S.MP4` | Zenodo record 17311890 (Matrice 4T) | CC-BY-4.0 | video samples removed, first 300 samples of the flight data |
| `p4rtk.MOV`, `p4rtk.SRT` | Zenodo record 23249633 (`video_srt_telemetry.mov`, `telemetry_srt.txt`, Phantom 4 RTK) | CC-BY-4.0 | video samples removed, renamed |
| `DJI_0100.MP4`, `.SRT` | Zenodo record 17678112 (Mavic 3) | CC-BY-4.0 | video samples removed, first 40 samples of the flight data |
| `DJI_20240802183101_0025_D.MP4` | huggingface.co/datasets/nominal-io/dji-drone-telemetry (Mini 4 Pro) | MIT | video samples removed, first 300 samples of the flight data, renamed |
| `m2zoom.SRT`, `mavic_2pro_new.SRT`, `matrice_300.srt`, `mix_p4rtk_mavic2pro.srt`, `mavic_2_style.SRT`, `p4_rtk.SRT` | github.com/JuanIrache/DJI_SRT_Parser, `samples/` | MIT (`LICENSE-DJI_SRT_Parser`) | none |
| `neo2_clip_nogps.SRT`, `avata2_clip.SRT` | github.com/CallMarcus/dji-drone-metadata-embedder | MIT (`LICENSE-dji-drone-metadata-embedder`) | none |
