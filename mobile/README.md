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

## Current native features

- The complete planner is packaged inside the application.
- Pantry photos can be taken with the camera or selected from the photo library.
- Email/password accounts and guest mode are available in the application.
- Signed-in users can permanently delete their account and cloud-saved plans.
- Camera and photo-library privacy descriptions are included in the iOS project.
- The app privacy manifest and export-compliance declaration are included.

Before testing account deletion, run both SQL files in `supabase/migrations` in
filename order. The second migration creates a protected
`delete_own_account()` function that can only delete the currently authenticated
user.

## Remaining submission work

- Configure the production Render deployment and verify the mobile config route.
- Test camera, photo-library, account creation, and account deletion on a real iPhone.
- Replace provisional icon and launch artwork with final production assets.
- Configure Apple signing, create the App Store Connect record, and upload to TestFlight.
- Complete App Privacy, age rating, support URL, screenshots, and review notes.
- Add Sign in with Apple before exposing any third-party login provider in the iOS app.

See `APP_STORE_SUBMISSION.md` for the prepared metadata, privacy answers,
review notes, screenshot sizes, and release checklist.
