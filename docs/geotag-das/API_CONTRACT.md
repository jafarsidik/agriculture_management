Semua endpoint: /api/method/geotag_das.api.<modul>.<fungsi>

auth.login_device(username, password, device_id, device_info) -> {token, user, role}
mobile.get_bundle(since?)            -> penugasan, blok/petak+boundary, jenis tanaman, tanaman existing, ringkasan RKP, setting validasi, logo
mobile.session_start(...) / session_end(...)
mobile.push_tracks(session, points[])
mobile.sync_batch(items[])           -> per item: {client_uuid, status: accepted|duplicate|rejected, reasons[]}
mobile.upload_photo(client_uuid, chunk_index, total_chunks, data)   (resumable)
gis.get_features(layer, bbox, zoom, filters) -> GeoJSON (klaster di server untuk zoom kecil)
gis.get_feature_detail(doctype, name)
gis.get_surveyor_live()              -> posisi terakhir, kecepatan, status
dashboard.get_progress(sk_rehab_das) -> doughnut + s-curve + ringkasan
report.generate(template, sk, periode) / export.create(tipe, filter)
share.get_public_view(token)