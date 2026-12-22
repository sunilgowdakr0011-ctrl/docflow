import {
  useState,
} from 'react'


export default function LoginPage({
  checking = false,
  busy = false,
  error = '',
  onLogin,
}) {
  const [email, setEmail] =
    useState('')

  const [
    password,
    setPassword,
  ] = useState('')

  const [
    showPassword,
    setShowPassword,
  ] = useState(false)


  const handleSubmit = (
    event
  ) => {
    event.preventDefault()

    if (
      checking ||
      busy
    ) {
      return
    }

    const safeEmail =
      email.trim()

    if (
      !safeEmail ||
      !password
    ) {
      return
    }

    onLogin?.({
      email: safeEmail,
      password,
    })
  }


  return (
    <main
      className="doclensLoginPage"
    >
      <style>{`
        .doclensLoginPage {
          min-height: 100vh; min-height: 100svh; width: 100%;
          display: grid; grid-template-columns: minmax(0, 1fr) minmax(340px, 440px);
          align-items: center; gap: clamp(40px, 7vw, 112px);
          padding: clamp(30px, 7vw, 110px) max(5vw, calc((100vw - 1240px) / 2));
          background: radial-gradient(ellipse at 18% 80%, #0c4c55 0%, transparent 55%), linear-gradient(135deg, #081626 0%, #102b40 100%);
          color: #eff8fa; box-sizing: border-box;
        }
        .doclensLoginPage .docflowLoginVisual { min-width: 0; max-width: 620px; }
        .doclensLoginPage .docflowLoginKicker { display: inline-flex; align-items: center; gap: 9px; color: #a4e5dc; font-size: 12px; letter-spacing: .13em; font-weight: 750; text-transform: uppercase; }
        .doclensLoginPage .docflowLoginKicker::before { content: ''; width: 8px; height: 8px; background: #5eead4; border-radius: 50%; }
        .doclensLoginPage .docflowLoginHeadline { margin: 20px 0 16px; color: #fff; font-size: clamp(36px, 4.6vw, 68px); line-height: 1.06; letter-spacing: -.045em; font-weight: 760; }
        .doclensLoginPage .docflowLoginHeadline span { display: block; color: #68e4d2; }
        .doclensLoginPage .docflowLoginCopy { color: #b7cbd5; font-size: 16px; line-height: 1.7; max-width: 460px; margin: 0; }
        .doclensLoginPage .docflowLoginGraphic { display: block; width: 100%; max-width: 510px; height: auto; margin: 34px 0 0; }
        .doclensLoginPage .docflowLoginCaption { color: #9ab6c2; font-size: 12px; letter-spacing: .04em; margin: 14px 0 0; }
        .doclensLoginPage .doclensLoginCard { width: 100%; min-width: 0; max-width: 440px; justify-self: center; padding: 38px; border: 1px solid #e2ebef; border-radius: 24px; background: #fff; color: #102b40; box-shadow: 0 28px 90px #0005; }
        .doclensLoginPage .doclensLoginBrand { display: flex; align-items: center; gap: 13px; margin-bottom: 34px; }
        .doclensLoginPage .doclensLoginLogo { display: grid; place-items: center; flex: 0 0 48px; height: 48px; border-radius: 14px; background: #087e82; color: white; }
        .doclensLoginPage .doclensLoginBrandText strong { display: block; color: #102b40; font-size: 25px; font-weight: 800; letter-spacing: -.8px; }
        .doclensLoginPage .doclensLoginBrandText span { display: block; margin-top: 4px; color: #526875; font-size: 12px; line-height: 1.4; }
        .doclensLoginPage .doclensLoginTitle { margin: 0 0 8px; color: #102b40; font-size: 29px; font-weight: 780; letter-spacing: -.8px; }
        .doclensLoginPage .doclensLoginIntro { margin: 0 0 26px; color: #526875; font-size: 14px; line-height: 1.55; }
        .doclensLoginPage .doclensLoginForm { display: grid; gap: 18px; }
        .doclensLoginPage .doclensLoginField { display: grid; gap: 8px; min-width: 0; }
        .doclensLoginPage .doclensLoginField label { color: #243e50; font-size: 13px; font-weight: 700; }
        .doclensLoginPage .doclensLoginField input { width: 100%; min-width: 0; height: 50px; padding: 0 14px; border: 1px solid #cbd9df; border-radius: 10px; background: #f8fafb; color: #102b40; font: inherit; outline: none; transition: border-color .15s, box-shadow .15s; }
        .doclensLoginPage .doclensLoginField input:focus { border-color: #087e82; box-shadow: 0 0 0 3px #087e8226; background: #fff; }
        .doclensLoginPage .doclensPasswordWrap { position: relative; }
        .doclensLoginPage .doclensPasswordWrap input { padding-right: 76px; }
        .doclensLoginPage .doclensPasswordToggle { position: absolute; right: 7px; top: 50%; transform: translateY(-50%); padding: 8px 10px; border: 0; border-radius: 7px; background: transparent; color: #08676d; cursor: pointer; font-size: 12px; font-weight: 750; }
        .doclensLoginPage .doclensPasswordToggle:focus-visible, .doclensLoginPage .doclensLoginButton:focus-visible { outline: 3px solid #20a8a2; outline-offset: 3px; }
        .doclensLoginPage .doclensLoginError { margin: 0; padding: 11px 12px; border: 1px solid #f6c8c8; border-radius: 10px; background: #fff1f1; color: #a72d2d; font-size: 13px; line-height: 1.4; overflow-wrap: anywhere; }
        .doclensLoginPage .doclensLoginButton { height: 50px; margin-top: 4px; border: 0; border-radius: 10px; background: #087e82; color: #fff; cursor: pointer; font-size: 14px; font-weight: 760; transition: background .15s; }
        .doclensLoginPage .doclensLoginButton:hover:not(:disabled) { background: #06676c; }
        .doclensLoginPage .doclensLoginButton:disabled, .doclensLoginPage .doclensPasswordToggle:disabled { opacity: .55; cursor: not-allowed; }
        .doclensLoginPage .doclensLoginChecking { min-height: 130px; display: grid; place-items: center; color: #526875; text-align: center; font-size: 14px; }
        .doclensLoginPage .doclensLoginFooter { margin: 26px 0 0; padding-top: 20px; border-top: 1px solid #e5edf0; color: #526875; text-align: center; font-size: 12px; }
        @media (max-width: 880px) { .doclensLoginPage { grid-template-columns: minmax(0, 1fr); gap: 28px; padding: 40px 24px; } .doclensLoginPage .docflowLoginVisual { justify-self: center; text-align: center; } .doclensLoginPage .docflowLoginCopy { margin: auto; } .doclensLoginPage .docflowLoginGraphic, .doclensLoginPage .docflowLoginCaption { display: none; } .doclensLoginPage .docflowLoginHeadline { font-size: 36px; margin: 12px 0; } }
        @media (max-width: 480px) { .doclensLoginPage { padding: 24px 16px; gap: 24px; } .doclensLoginPage .doclensLoginCard { padding: 25px 21px; border-radius: 18px; } .doclensLoginPage .docflowLoginHeadline { font-size: 32px; } .doclensLoginPage .docflowLoginCopy { font-size: 14px; } }
        @media (prefers-reduced-motion: reduce) { .doclensLoginPage * { transition: none !important; } }

      
        /* DocFlow login viewport fit - login page only */

        @media (min-width: 881px) {
          .doclensLoginPage {
            min-height: 100vh;
            min-height: 100dvh;
            padding-block: clamp(16px, 4vh, 48px);
            padding-block: clamp(16px, 4dvh, 48px);
          }
        }

        @media (min-width: 881px) and (max-height: 800px) {
          .doclensLoginPage .doclensLoginCard {
            padding: clamp(20px, 4vh, 34px);
          }

          .doclensLoginPage .doclensLoginBrand {
            margin-bottom: 22px;
          }

          .doclensLoginPage .doclensLoginIntro {
            margin-bottom: 18px;
          }

          .doclensLoginPage .doclensLoginForm {
            gap: 13px;
          }

          .doclensLoginPage .doclensLoginFooter {
            margin-top: 18px;
            padding-top: 14px;
          }

          .doclensLoginPage .docflowLoginGraphic {
            max-width: min(510px, 68vh);
            margin-top: 24px;
          }

          .doclensLoginPage .docflowLoginHeadline {
            font-size: clamp(36px, min(4.6vw, 9vh), 68px);
          }
        }

        @media (min-width: 881px) and (max-height: 650px) {
          .doclensLoginPage {
            padding-block: 14px;
          }

          .doclensLoginPage .doclensLoginCard {
            padding: 20px 26px;
          }

          .doclensLoginPage .doclensLoginBrand {
            margin-bottom: 14px;
          }

          .doclensLoginPage .doclensLoginIntro {
            margin-bottom: 12px;
          }

          .doclensLoginPage .doclensLoginForm {
            gap: 10px;
          }

          .doclensLoginPage .doclensLoginField {
            gap: 5px;
          }

          .doclensLoginPage .doclensLoginField input,
          .doclensLoginPage .doclensLoginButton {
            height: 44px;
          }

          .doclensLoginPage .doclensLoginFooter {
            margin-top: 14px;
            padding-top: 10px;
          }

          .doclensLoginPage .docflowLoginGraphic {
            max-width: min(510px, 58vh);
            margin-top: 16px;
          }
        }

`}</style>


      <aside className="docflowLoginVisual" aria-label="SK AIR SHAFT introduction">
        <div className="docflowLoginKicker">Intelligent document automation</div>
        <div className="docflowLoginHeadline">Documents.<span>Simplified.</span></div>
        <p className="docflowLoginCopy">Turn commercial invoices into structured export documentation, with a familiar Excel workflow.</p>
        <svg className="docflowLoginGraphic" viewBox="0 0 500 230" fill="none" aria-hidden="true" focusable="false">
          <defs>
            <linearGradient id="dfCard" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#214b60"/><stop offset="1" stopColor="#0d3546"/></linearGradient>
          </defs>
          <rect x="8" y="24" width="484" height="180" rx="24" fill="#0b2234" fillOpacity=".6" stroke="#416476"/>
          <path d="M147 114H208M292 114H353" stroke="#6cbdc0" strokeWidth="1.5" strokeDasharray="5 6"/>
          <path d="m201 108 7 6-7 6m145-12 7 6-7 6" stroke="#6ee7d8" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
          <rect x="30" y="49" width="110" height="126" rx="15" fill="url(#dfCard)" stroke="#4e7785"/>
          <path d="M57 69h38l18 18v58H57z" fill="#dbeef0" stroke="#fff" strokeLinejoin="round"/>
          <path d="M95 69v18h18M68 102h33M68 113h33M68 124h24" stroke="#567c86" strokeWidth="2" strokeLinecap="round"/>
          <rect x="68" y="133" width="35" height="15" rx="4" fill="#a13b4c"/><text x="85.5" y="144" fill="white" fontSize="9" fontWeight="700" textAnchor="middle">PDF</text>
          <rect x="215" y="77" width="70" height="74" rx="19" fill="#12777b" stroke="#65ded1"/>
          <path d="M250 89l6 19 19 6-19 6-6 19-6-19-19-6 19-6z" fill="#b4fff0"/>
          <rect x="360" y="49" width="110" height="126" rx="15" fill="url(#dfCard)" stroke="#4e7785"/>
          <rect x="381" y="77" width="68" height="69" rx="6" fill="#e1f5ef"/><path d="M381 83a6 6 0 0 1 6-6h56a6 6 0 0 1 6 6v13h-68z" fill="#187d67"/>
          <path d="M398 96v50m17-50v50m17-50v50m-51-34h68m-68 17h68" stroke="#79b6a8"/>
          <text x="85" y="191" fill="#c7dfe4" fontSize="11" textAnchor="middle">Invoice</text><text x="250" y="174" fill="#c7dfe4" fontSize="11" textAnchor="middle">Analyze</text><text x="415" y="191" fill="#c7dfe4" fontSize="11" textAnchor="middle">Excel</text>
        </svg>
        <p className="docflowLoginCaption">UPLOAD &nbsp; / &nbsp; ANALYZE &nbsp; / &nbsp; REVIEW &nbsp; / &nbsp; EXPORT</p>
      </aside>

      <section
        className="doclensLoginCard"
        aria-labelledby="doclensLoginTitle"
      >
        <div
          className="doclensLoginBrand"
        >
          <div
            className="doclensLoginLogo"
            aria-hidden="true"
          >
            <svg width="26" height="26" viewBox="0 0 28 28" fill="none" aria-hidden="true" focusable="false"><path d="M6 3.5h10l6 6V24H6z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round"/><path d="M16 3.5v6h6M10 14h8M10 18h8M14 14v7" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round"/></svg>
          </div>

          <div
            className="doclensLoginBrandText"
          >
            <strong>
              SK AIR SHAFT
            </strong>

            <span>
              Invoice-to-Export Documentation
            </span>
          </div>
        </div>


        {
          checking
            ? (
              <div
                className="doclensLoginChecking"
                role="status"
              >
                Securing your workspace...
              </div>
            )
            : (
              <>
                <h1
                  id="doclensLoginTitle"
                  className="doclensLoginTitle"
                >
                  Welcome back
                </h1>

                <p
                  className="doclensLoginIntro"
                >
                  Enter your authorized SK AIR SHAFT
                  credentials to continue.
                </p>


                <form
                  className="doclensLoginForm"
                  onSubmit={handleSubmit}
                >
                  <div
                    className="doclensLoginField"
                  >
                    <label
                      htmlFor="doclensEmail"
                    >
                      Email
                    </label>

                    <input
                      id="doclensEmail"
                      name="email"
                      type="email"
                      autoComplete="username"
                      inputMode="email"
                      value={email}
                      onChange={(
                        event
                      ) =>
                        setEmail(
                          event.target.value
                        )
                      }
                      disabled={busy}
                      required
                    />
                  </div>


                  <div
                    className="doclensLoginField"
                  >
                    <label
                      htmlFor="doclensPassword"
                    >
                      Password
                    </label>

                    <div
                      className="doclensPasswordWrap"
                    >
                      <input
                        id="doclensPassword"
                        name="password"
                        type={
                          showPassword
                            ? 'text'
                            : 'password'
                        }
                        autoComplete="current-password"
                        value={password}
                        onChange={(
                          event
                        ) =>
                          setPassword(
                            event.target.value
                          )
                        }
                        disabled={busy}
                        required
                      />

                      <button
                        className="doclensPasswordToggle"
                        type="button"
                        onClick={() =>
                          setShowPassword(
                            (current) =>
                              !current
                          )
                        }
                        disabled={busy}
                        aria-label={
                          showPassword
                            ? 'Hide password'
                            : 'Show password'
                        }
                      >
                        {
                          showPassword
                            ? 'Hide'
                            : 'Show'
                        }
                      </button>
                    </div>
                  </div>


                  {
                    error
                      ? (
                        <p
                          className="doclensLoginError"
                          role="alert"
                        >
                          {error}
                        </p>
                      )
                      : null
                  }


                  <button
                    className="doclensLoginButton"
                    type="submit"
                    disabled={
                      busy ||
                      !email.trim() ||
                      !password
                    }
                  >
                    {
                      busy
                        ? 'Signing in...'
                        : 'Sign in'
                    }
                  </button>
                </form>
              </>
            )
        }


        <p
          className="doclensLoginFooter"
        >
          Authorized access only
        </p>
      </section>
    </main>
  )
}
