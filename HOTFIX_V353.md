# v3.5.3 BETA startup hotfix

The app now requires its own APP_VERSION instead of the stale 3.4.6 BETA constant. Deployment and stale-report messages use the current version. The actual audio engine, including hum detection, is unchanged. Startup regression tests exercise the bundled engine, reject a stale engine and handle a missing engine using a mocked Streamlit interface. All three startup tests and six hum tests passed. Live deployment was not tested.
