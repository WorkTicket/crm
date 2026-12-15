# Kinexis CRM

Windows desktop CRM for Facebook and text cold outreach, with a local API and inbox folder for Grok.

## Run / build (on Windows, needs Node 20+)
    npm install
    npm start            # run the app
    npm test             # API tests
    npm run dist:win     # build installer into release/

## Grok
Open the app, go to the Grok connection page, copy the instructions and key.
API: http://127.0.0.1:4821  |  Inbox: Documents\Kinexis CRM\Grok\inbox

## Layout
main.js, preload.js (Electron) | server/ (local API, store, inbox) | renderer/ (UI) | build/ (generators, icon)

## Get the Windows installer without installing Node
Open the repo's **Actions** tab, pick the latest "Build Windows app" run, and download the
**Kinexis-CRM-Windows** artifact (Setup and Portable .exe). Tag a release (`git tag v1.0.0 && git push --tags`) to publish them under Releases.
