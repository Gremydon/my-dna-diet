Local OCR assets from npm, Apache-2.0. Keep the licenses with the files.
- tesseract.js@6.0.1 (dist/tesseract.min.js and worker.min.js, with notices)
- tesseract.js-core@6.0.0 (portable LSTM WebAssembly build)
- @tesseract.js-data/eng@1.0.0 (4.0.0_best_int/eng.traineddata.gz from tessdata_fast)

Serve these files unchanged over HTTPS. The model is a gzip file, so avoid an extra Content-Encoding header for that file.
