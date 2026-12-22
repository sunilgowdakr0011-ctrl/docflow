import { useEffect, useRef } from 'react'
export default function HomePage({
  pdfFile,
  progress,
  status,
  onFileChange,
  onAnalyze,
  onGenerate,
  onLogout,
  logoutBusy = false,
}) {
  const openPicker = () => {
    document
      .getElementById('pdf')
      ?.click()
  }


  // DOCLENS_AUTO_PREVIEW_V2

  const docLensAutoPreviewRef = useRef(false)

  const docLensSawFreshProgressRef = useRef(false)


  const handleDocLensAnalyze = async () => {

    docLensAutoPreviewRef.current = true

    docLensSawFreshProgressRef.current =

      Number(progress || 0) < 100


    try {

      await onAnalyze()

    } catch (error) {

      docLensAutoPreviewRef.current = false

      docLensSawFreshProgressRef.current = false

      throw error

    }

  }


  useEffect(() => {

    if (!docLensAutoPreviewRef.current) {

      return

    }


    const currentProgress =

      Number(progress || 0)


    if (currentProgress < 100) {

      docLensSawFreshProgressRef.current = true

    }


    if (

      docLensSawFreshProgressRef.current &&

      currentProgress >= 100

    ) {

      docLensAutoPreviewRef.current = false

      docLensSawFreshProgressRef.current = false


      onGenerate()

    }

  }, [

    progress,

    onGenerate,

  ])


  const handleUploadKeyDown = (
    event
  ) => {
    if (
      event.key === 'Enter' ||
      event.key === ' '
    ) {
      event.preventDefault()
      openPicker()
    }
  }

  // DOCFLOW_CENTERED_HOME_V3
  const percentage = Math.min(100, Math.max(0, Number(progress) || 0))
  const processing = percentage > 0 && percentage < 100
  const fileSize = pdfFile && Number.isFinite(pdfFile.size)
    ? (pdfFile.size >= 1048576 ? `${(pdfFile.size / 1048576).toFixed(2)} MB` : `${Math.max(1, Math.ceil(pdfFile.size / 1024))} KB`)
    : ''

  return (
    <>
      <style>{`
        #homePage { min-height: 100vh; color: #102b40; background: radial-gradient(ellipse 570px 330px at -10% 5%, #d8efee 0%, #e4f2f3 71%, transparent 72%), radial-gradient(ellipse 620px 380px at 110% 110%, #d2ebeb 0%, #e2f1f2 70%, transparent 71%), #eef3f8; }
        #homePage .df3-shell { min-height: 100vh; }
        #homePage .df3-header { background: #102b40; border-bottom: 3px solid #087e82; }
        #homePage .df3-nav { max-width: 1320px; margin: auto; display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 15px 24px; }
        #homePage .df3-brand { display: flex; align-items: center; gap: 14px; min-width: 0; color: #fff; }
        #homePage .df3-logo { display: grid; place-items: center; flex: 0 0 46px; height: 46px; border-radius: 12px; background: linear-gradient(145deg,#079694,#086d76); color: white; }
        #homePage .df3-brand strong { display: block; font-size: 24px; line-height: 1.1; letter-spacing: -.5px; }
        #homePage .df3-brand small { display: block; margin-top: 5px; font-size: 12px; color: #d6e7ef; line-height: 1.35; }
        #homePage .df3-logout { background: #fff; color: #102b40; border: 1px solid #dbe5eb; padding: 10px 18px; border-radius: 9px; font-size: 14px; font-weight: 700; cursor: pointer; white-space: nowrap; }
        #homePage .df3-logout:hover:not(:disabled) { background: #e6f5f3; }
        #homePage .df3-logout:disabled { opacity: .6; cursor: not-allowed; }
        #homePage .df3-main { width: 100%; max-width: 930px; margin: auto; padding: clamp(20px,3vh,35px) 20px 14px; }
        #homePage .df3-intro { text-align: center; margin-bottom: clamp(18px,3vh,30px); }
        #homePage .df3-kicker { display: inline-block; background: #d9efed; border: 1px solid #cbe7e5; color: #086b71; font-size: 11px; font-weight: 800; letter-spacing: .13em; padding: 8px 11px; border-radius: 7px; }
        #homePage .df3-intro h1 { margin: 12px 0 8px; font-size: clamp(31px,4.1vw,52px); font-weight: 760; line-height: 1.1; letter-spacing: -.04em; color: #102b40; }
        #homePage .df3-intro p { max-width: 680px; margin: auto; color: #526875; font-size: 16px; line-height: 1.45; }
        #homePage .df3-workflow { max-width: 850px; margin: auto; padding: clamp(16px,2.5vw,29px); background: #fff; border: 1px solid #dce6ed; border-radius: 24px; box-shadow: 0 16px 44px #18374c0c; }
        #homePage .df3-upload { width: 100%; display: block; text-align: left; background: #edf8f7; color: #102b40; border: 1px solid #d5ece9; border-radius: 17px; padding: 16px 25px 22px; cursor: pointer; }
        #homePage .df3-upload:hover { background: #e5f4f2; border-color: #92c9c5; }
        #homePage .df3-step { display: block; color: #086b71; font-size: 12px; font-weight: 800; letter-spacing: .09em; margin-bottom: 14px; }
        #homePage .df3-row { display: flex; align-items: flex-start; gap: 21px; padding: 0 12px; }
        #homePage .df3-icon { display: grid; place-items: center; background: #d9efed; color: #087e82; width: 59px; height: 59px; flex: 0 0 59px; border-radius: 13px; }
        #homePage .df3-copy { flex: 1; min-width: 0; }
        #homePage .df3-copy strong { display: block; font-size: clamp(16px,2vw,20px); font-weight: 750; line-height: 1.3; }
        #homePage .df3-copy small { display: block; font-size: 14px; color: #526875; line-height: 1.45; margin-top: 4px; }
        #homePage .df3-file { display: flex; align-items: center; gap: 11px; margin-top: 13px; padding: 10px 12px; border-radius: 10px; border: 1px solid #dbe5eb; background: #f6f9fb; color: #18384e; font-size: 13px; min-height: 43px; }
        #homePage .df3-file svg { flex-shrink: 0; }
        #homePage .df3-file-name { min-width: 0; flex: 1; overflow-wrap: anywhere; }
        #homePage .df3-file-size { color: #526875; flex-shrink: 0; font-size: 12px; }
        #homePage .df3-check { display: grid; place-items: center; background: #087e82; color: white; width: 21px; height: 21px; border-radius: 50%; flex: 0 0 21px; }
        #homePage .df3-down { display: grid; place-items: center; margin: 0 auto; width: 40px; height: 40px; border-radius: 50%; background: #d9f4f1; color: #087e82; transform: translateY(0); }
        #homePage .df3-analyze { background: linear-gradient(110deg,#087d80,#00777d); color: white; border-radius: 17px; margin-top: 5px; padding: 16px 25px 20px; border: 1px solid #087e82; }
        #homePage .df3-analyze .df3-step { color: #e6fcf8; }
        #homePage .df3-analyze-btn { display: block; width: 100%; padding: 0; border: 0; background: transparent; color: white; text-align: left; cursor: pointer; border-radius: 8px; }
        #homePage .df3-analyze-btn:disabled { cursor: wait; }
        #homePage .df3-analyze-btn .df3-row { align-items: center; }
        #homePage .df3-analyze .df3-icon { background: #ffffff25; color: #fff; }
        #homePage .df3-analyze .df3-copy small { color: #e3f8f7; }
        #homePage .df3-analyze-btn:hover:not(:disabled) .df3-icon { background: #ffffff40; }
        #homePage .df3-run-arrow { font-size: 23px; color: #e2faf8; }
        #homePage .df3-progress { margin: 10px 12px 0 92px; }
        #homePage .df3-progress-line { display: flex; align-items: center; gap: 16px; }
        #homePage .df3-track { height: 12px; flex: 1; min-width: 0; border-radius: 99px; background: #ffffff42; overflow: hidden; }
        #homePage .df3-track i { display: block; height: 100%; background: #c5f6f4; border-radius: inherit; transition: width .35s; }
        #homePage .df3-percent { font-size: 13px; font-weight: 700; white-space: nowrap; }
        #homePage .df3-status { margin-top: 7px; font-size: 12px; line-height: 1.45; color: #e3f8f7; overflow-wrap: anywhere; }
        #homePage .df3-footer { display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 10px 22px; color: #526875; font-size: 13px; padding: 0 20px 20px; }
        #homePage .df3-footer i { width: 5px; height: 5px; background: #087e82; border-radius: 50%; }
        #homePage button:focus-visible, #homePage .df3-upload:focus-visible { outline: 3px solid #50bdbd; outline-offset: 3px; }
        @media (max-width: 600px) { #homePage .df3-nav { padding: 12px 16px; } #homePage .df3-logo { flex-basis: 38px; height: 38px; } #homePage .df3-brand { gap: 9px; } #homePage .df3-brand strong { font-size: 20px; } #homePage .df3-brand small { font-size: 10px; } #homePage .df3-logout { padding: 8px 12px; } #homePage .df3-main { padding: 22px 12px 12px; } #homePage .df3-intro p { font-size: 14px; } #homePage .df3-workflow { padding: 13px; border-radius: 17px; } #homePage .df3-upload, #homePage .df3-analyze { padding: 14px; } #homePage .df3-row { padding: 0; gap: 10px; } #homePage .df3-icon { width: 40px; height: 40px; flex-basis: 40px; border-radius: 10px; } #homePage .df3-icon svg { width: 24px; height: 24px; } #homePage .df3-copy small { font-size: 12px; } #homePage .df3-file { flex-wrap: wrap; gap: 6px; padding: 8px; } #homePage .df3-file-name { flex-basis: calc(100% - 30px); } #homePage .df3-progress { margin: 12px 0 0 50px; } #homePage .df3-progress-line { gap: 8px; flex-wrap: wrap; } #homePage .df3-track { min-width: 72px; } #homePage .df3-percent { font-size: 11px; } #homePage .df3-footer { gap: 8px 12px; font-size: 12px; } }
        @media (prefers-reduced-motion: reduce) { #homePage .df3-track i { transition: none; } }
      
        /* DOCFLOW_HOME_VIEWPORT_FIT_V1 */

        #homePage,
        #homePage .df3-shell {
          min-height: 100vh;
          min-height: 100dvh;
        }

        @media (min-width: 601px) and (max-height: 900px) {
          #homePage .df3-nav { padding-block: 10px; }
          #homePage .df3-main { padding-block: 16px 12px; }
          #homePage .df3-intro { margin-bottom: 16px; }
          #homePage .df3-intro h1 {
            font-size: clamp(30px, 5.8vh, 48px);
            margin: 8px 0 6px;
          }

          #homePage .df3-workflow { padding: 18px; }

          #homePage .df3-upload,
          #homePage .df3-analyze {
            padding-block: 12px 15px;
          }

          #homePage .df3-step { margin-bottom: 9px; }

          #homePage .df3-file {
            margin-top: 9px;
            padding-block: 8px;
            min-height: 36px;
          }

          #homePage .df3-down {
            width: 32px;
            height: 32px;
          }

          #homePage .df3-progress { margin-top: 8px; }
          #homePage .df3-footer { padding-bottom: 12px; }
        }

        @media (min-width: 601px) and (max-height: 700px) {
          #homePage .df3-nav { padding-block: 8px; }

          #homePage .df3-logo {
            flex-basis: 40px;
            height: 40px;
          }

          #homePage .df3-main { padding-block: 12px 9px; }
          #homePage .df3-intro { margin-bottom: 12px; }
          #homePage .df3-kicker { padding-block: 5px; }

          #homePage .df3-intro h1 {
            font-size: clamp(28px, 5.8vh, 42px);
          }

          #homePage .df3-intro p { font-size: 14px; }
          #homePage .df3-workflow { padding: 14px; }

          #homePage .df3-upload,
          #homePage .df3-analyze {
            padding-block: 10px 12px;
          }

          #homePage .df3-step { margin-bottom: 7px; }

          #homePage .df3-icon {
            width: 48px;
            height: 48px;
            flex-basis: 48px;
          }

          #homePage .df3-file { margin-top: 7px; }

          #homePage .df3-down {
            width: 28px;
            height: 28px;
          }

          #homePage .df3-down svg {
            width: 19px;
            height: 19px;
          }

          #homePage .df3-progress {
            margin-top: 6px;
            margin-left: 81px;
          }

          #homePage .df3-footer { padding-bottom: 9px; }
        }

        @media (min-width: 601px) and (max-height: 580px) {
          #homePage .df3-main { padding-block: 8px 6px; }
          #homePage .df3-intro { margin-bottom: 8px; }
          #homePage .df3-intro h1 { margin: 5px 0 4px; }
          #homePage .df3-workflow { padding: 10px; }

          #homePage .df3-upload,
          #homePage .df3-analyze {
            padding-block: 8px 10px;
          }

          #homePage .df3-step { margin-bottom: 5px; }

          #homePage .df3-down {
            width: 25px;
            height: 25px;
          }

          #homePage .df3-footer { padding-bottom: 6px; }
        }


        /* DOCFLOW_HOME_VERTICAL_CENTER_V1 */

        #homePage .df3-shell {
          min-height: 100vh;
          min-height: 100dvh;
          display: flex;
          flex-direction: column;
        }

        #homePage .df3-main {
          flex: 1;
          display: flex;
          flex-direction: column;
          justify-content: center;
          padding-top: 18px;
          padding-bottom: 18px;
        }

        @media (min-width: 601px) {
          #homePage .df3-main {
            min-height: calc(100vh - 92px);
            min-height: calc(100dvh - 92px);
          }
        }

        @media (min-width: 601px) and (max-height: 900px) {
          #homePage .df3-main {
            padding-top: 12px;
            padding-bottom: 12px;
          }
        }

        @media (min-width: 601px) and (max-height: 700px) {
          #homePage .df3-main {
            padding-top: 8px;
            padding-bottom: 8px;
          }
        }

        @media (max-width: 600px) {
          #homePage .df3-main {
            justify-content: flex-start;
          }
        }


        /* DOCFLOW_HOME_GROUP_CENTER_V2 */

        @media (min-width: 601px) {

          #homePage .df3-shell {
            min-height: 100vh;
            min-height: 100dvh;
            display: flex;
            flex-direction: column;
          }

          #homePage .df3-header {
            flex: 0 0 auto;
          }

          #homePage .df3-main {
            flex: 0 0 auto;
            display: block;
            width: 100%;
            min-height: 0;
            margin: auto auto 0;
            padding-block: 10px 8px;
          }

          #homePage .df3-intro {
            margin-bottom: 14px;
          }

          #homePage .df3-workflow {
            width: 100%;
            margin: 0 auto;
          }

          #homePage .df3-footer {
            flex: 0 0 auto;
            margin: 0 0 auto;
            padding-bottom: 10px;
          }
        }

`}</style>
      <div id="homePage" className="page active">
        <div className="df3-shell">
          <header className="df3-header">
            <div className="df3-nav">
              <div className="df3-brand">
                <div className="df3-logo" aria-hidden="true"><svg width="27" height="27" viewBox="0 0 28 28" fill="none"><path d="M6 3.5h10l6 6V24H6zM16 3.5v6h6M10 14h8M10 18h8M14 14v7" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" strokeLinecap="round"/></svg></div>
                <div><strong>SK AIR SHAFT</strong><small>Invoice-to-Export Documentation</small></div>
              </div>
              {onLogout && <button type="button" className="df3-logout" onClick={onLogout} disabled={logoutBusy || processing}>{logoutBusy ? 'Logging out...' : 'Logout'}</button>}
            </div>
          </header>
          <main className="df3-main">
            <div className="df3-intro">
              <span className="df3-kicker">INTELLIGENT DOCUMENT PROCESSING</span>
              <h1>Document Analyzer</h1>
              <p>Convert commercial invoice PDFs into structured export documents<br className="df3-desktop-break"/> with intelligent data extraction.</p>
            </div>
            <section className="df3-workflow" aria-label="Export document workflow">
              <div className="df3-upload" role="button" tabIndex={0} onClick={openPicker} onKeyDown={handleUploadKeyDown} aria-label="Upload Commercial Invoice PDF">
                <span className="df3-step">01 / UPLOAD</span>
                <div className="df3-row">
                  <span className="df3-icon" aria-hidden="true"><svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8M8 17h6"/></svg></span>
                  <div className="df3-copy">
                    <strong>Upload Commercial Invoice PDF</strong>
                    <small>Choose the commercial invoice you want to process.</small>
                    <div className="df3-file" id="pdfName">
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" strokeLinecap="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8M8 17h6"/></svg>
                      <span className="df3-file-name">{pdfFile ? pdfFile.name : 'No PDF selected — click to browse'}</span>
                      {pdfFile && <><span className="df3-file-size">{fileSize}</span><span className="df3-check" aria-label="File selected"><svg width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="m3.5 8 3 3 6-6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/></svg></span></>}
                    </div>
                  </div>
                </div>
              </div>
              <input id="pdf" type="file" accept=".pdf,application/pdf" hidden onChange={event => onFileChange(event.target.files?.[0] || null)}/>
              <div className="df3-down" aria-hidden="true"><svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 4v15m-7-7 7 7 7-7"/></svg></div>
              <div className="df3-analyze">
                <span className="df3-step">02 / ANALYZE</span>
                <button id="analyzeBtn" className="df3-analyze-btn" type="button" onClick={handleDocLensAnalyze} disabled={processing} aria-busy={processing}>
                  <span className="df3-row">
                    <span className="df3-icon" aria-hidden="true"><svg width="34" height="34" viewBox="0 0 32 32" fill="currentColor"><path d="M16 1c2.5 9 6 12.5 15 15-9 2.5-12.5 6-15 15C13.5 22 10 18.5 1 16 10 13.5 13.5 10 16 1Z"/></svg></span>
                    <span className="df3-copy"><strong>Analyze PDF</strong><small>Extract and review document data.</small></span>
                    {!processing && <span className="df3-run-arrow" aria-hidden="true">&#8594;</span>}
                  </span>
                </button>
                {(percentage > 0 || status) && <div id="progressWrap" className="df3-progress">
                  {percentage > 0 && <div className="df3-progress-line">
                    <div className="df3-track" role="progressbar" aria-label="PDF analysis progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={percentage}><i id="bar" style={{width: `${percentage}%`}}/></div>
                    <span className="df3-percent">{processing ? 'Processing...' : 'Complete'} {percentage}%</span>
                  </div>}
                  <div id="status" className="df3-status" role="status">{status}</div>
                </div>}
              </div>
            </section>
          </main>
          <footer className="df3-footer"><span>PDF Extraction</span><i aria-hidden="true"/><span>Data Review</span><i aria-hidden="true"/><span>Excel Export</span></footer>
        </div>
      </div>
    </>
  )
}
