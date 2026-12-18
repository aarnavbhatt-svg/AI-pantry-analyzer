# NutriCraft for iOS

The native application is built with Capacitor. Its interface is packaged inside
the app while the Flask meal-planning API remains on Render.

## Local setup

```sh
npm install
npm run sync
npm run open
```

Requires Node.js 24 or newer and the current Xcode release. The iOS platform is
already included in this repository; `npm run sync` copies web changes and
updates the native packages.

The provisional bundle identifier is `com.aarnavbhatt.nutricraft`. Confirm it before creating the App Store Connect record because the identifier cannot be changed after submission.

The generated app currently targets iOS 16 or newer and uses Swift Package
Manager for Capacitor dependencies. `npm run build:web` creates the packaged
interface from the shared website template and points meal requests at the
production API.

## Planned native work

- Package the complete planner instead of loading the hosted website.
- Use the native camera/photo picker for pantry photos.
- Add native Sign in with Apple and Google callback handling.
- Add share, haptics, offline saved plans, and in-app account deletion.
- Add production icons, launch assets, privacy declarations, and review metadata.
