# Alpaka App Store submission

This file is the working source of truth for version 1.0. Copy the approved text
into App Store Connect when the signed build is ready.

## Product information

- **Name:** Alpaka
- **Subtitle:** AI meals from your pantry
- **Primary category:** Food & Drink
- **Secondary category:** Lifestyle
- **Bundle ID:** `com.aarnavbhatt.nutricraft`
- **Version:** `1.0`
- **Copyright:** Confirm the developer's legal name and year in App Store Connect.
- **Privacy policy URL:** `https://ai-pantry-analyzer.onrender.com/privacy`
- **Support URL:** `https://ai-pantry-analyzer.onrender.com/support`
- **Terms URL:** `https://ai-pantry-analyzer.onrender.com/terms`

### Promotional text

Turn ingredients you already have into three practical meals, clear recipes,
and one useful shopping list—personalized for your kitchen.

### Description

Alpaka turns what is already in your kitchen into a practical day of
meals.

Enter your pantry ingredients or add a pantry photo, then choose your diet,
cuisine, servings, schedule, and available equipment. Alpaka creates a
breakfast, lunch, and dinner with step-by-step recipes and one combined
shopping list.

Features:

- Build meal plans around ingredients you already have.
- Take a pantry photo or choose one from your library.
- Adjust diet, cuisine, servings, cooking time, and equipment.
- Review recipes, estimated macronutrients, and a checkable shopping list.
- Save plans on your device, or create an optional account to sync them.
- Use the core planner without creating an account.

Alpaka uses AI, which can make mistakes. Always check allergens, dietary
requirements, food safety, quantities, cooking instructions, and nutritional
estimates yourself. Alpaka does not provide medical advice.

### Keywords

`meal planner,pantry,recipes,shopping list,ingredients,cooking,AI,food waste`

## App Privacy answers

Alpaka does not track users and does not use data for advertising.

| Data type | Linked to user | Tracking | Purpose |
| --- | --- | --- | --- |
| Email address | Yes | No | App functionality (authentication) |
| User ID | Yes | No | App functionality (account and username) |
| Other user content | Yes | No | App functionality and product personalization (saved plans, pantry and preference inputs) |
| Photos or videos | No | No | App functionality and product personalization (optional pantry-photo analysis) |

The bundled `PrivacyInfo.xcprivacy` uses the same answers. If the product's
data flow or third-party services change, update both the manifest and App Store
Connect before release.

## App Review notes

Alpaka can be fully evaluated in guest mode; an account is optional. Tap
**See an example** to inspect a sample plan without making an AI request. To
create a new plan, add pantry ingredients, adjust the preferences, and tap
**Create my meal plan**. Generation normally takes 15–45 seconds.

Camera and photo-library access are optional and requested only after the user
chooses the matching photo action. The image is used for that meal-planning
request and is not saved by Alpaka.

To test accounts, use the reviewer credentials entered in App Store Connect.
To permanently delete an account, open the signed-in account screen, tap
**Delete my account**, and confirm **Permanently delete**. This removes the
Supabase authentication record, profile, and cloud-saved plans.

The iOS version intentionally offers first-party email/password accounts only.
Google sign-in is hidden in the iOS app. If a social login is added later, add
an App Review Guideline 4.8-compliant equivalent option (normally Sign in with
Apple) before exposing it.

## Required assets

- Final 1024 × 1024 app icon, with no transparency. The developer is supplying
  this asset; replace the current Capacitor placeholder before archiving.
- At least one iPhone screenshot at an accepted Dynamic Island medium-display
  size (for example 1179 × 2556 portrait).
- At least one 13-inch iPad screenshot because the current target supports
  iPad (2064 × 2752 or 2048 × 2732 portrait).
- Recommended screenshot story: pantry entry, personalized plan, recipe detail,
  shopping list, and optional cross-device account saving.

## Release gates

- [x] The public-facing product name is consistently updated to Alpaka across the app, permission prompts, support pages, privacy policy, terms, and submission metadata.
- [x] `npm run preflight` validates the packaged app, metadata, privacy declarations, native bridge, version/build number, supported device families, and required URLs.
- [x] Generic iOS Simulator build compiles without code signing.
- [x] Release device build compiles and passes Xcode's store-bundle validation without code signing.
- [x] On December 20, 2026, the renamed `Alpaka` scheme compiled in Release for both generic iOS Simulator and generic physical iOS device destinations.
- [x] On December 20, 2026, the Release build launched successfully in an iPhone 18 Pro simulator and the primary mobile layout was visually verified.
- [x] Native camera and photo-library controls are implemented.
- [x] Privacy policy, terms, and public support page are available in code.
- [x] In-app account deletion is implemented in code.
- [x] Privacy manifest and export-compliance setting are in the Xcode project.
- [x] Both Supabase migrations are applied in production; on December 19, 2026 the deletion RPC was confirmed to exist and reject anonymous callers with HTTP 401.
- [ ] Test production deletion using a dedicated disposable account, then confirm its profile and saved plans are removed.
- [x] Confirmed on December 19, 2026 that `https://ai-pantry-analyzer.onrender.com/api/mobile-config` returns the production public Supabase URL and anon key.
- [ ] Replace the placeholder icon with the developer's final 1024 × 1024 PNG.
- [ ] Select the Apple Developer team in Xcode and confirm the final bundle ID.
- [ ] Test sign-up, sign-in, password reset, plan save/sync, deletion, camera, and photo library on a physical iPhone.
- [ ] Visually test the supported layout on a 13-inch iPad simulator or remove iPad support intentionally. The iPad-targeted binary compiles, but the local iPad simulator was blocked in Apple's first-boot data migration on December 20, 2026.
- [ ] Create a dedicated App Review test account and put its credentials in the secure App Review field.
- [ ] Capture and upload iPhone and iPad screenshots.
- [ ] Archive with a Release configuration and upload to TestFlight.
- [ ] Complete age rating (expected 4+ if all answers remain “None”) and App Privacy using the table above.
- [ ] Add the build, review contact, review notes, and release choice; then submit for review.

Do not commit passwords, Apple certificates, provisioning profiles, Supabase
service-role keys, App Store Connect API keys, or reviewer credentials.

## TestFlight signing handoff

The Apple Account Holder should enter their own credentials directly in Xcode;
credentials and verification codes must not be shared or committed.

1. In Xcode, open **Xcode → Settings → Accounts**.
2. Click **+**, choose **Apple Account**, and have the Account Holder sign in.
3. Open the Alpaka target and choose **Signing & Capabilities**.
4. Leave **Automatically manage signing** enabled and select the paid team.
5. Confirm that Xcode reports no signing errors for
   `com.aarnavbhatt.nutricraft`.
6. Create the matching app record in App Store Connect, archive the Release
   build, and upload it through Xcode Organizer.

If the membership is enrolled as an organization, the Account Holder should
prefer inviting the developer's separate Apple ID through **Users and Access**
instead of sharing an Apple ID.
