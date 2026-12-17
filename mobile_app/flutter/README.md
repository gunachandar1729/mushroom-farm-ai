# MycoField Flutter client

This is a secondary Flutter/Dart client prototype for the FastAPI app. Its current
screens are Home, Camera, Growth, Alerts, and AI. Growth/AI screens are retained
prototype UI and are outside the current mushroom/contamination submission
scope. The app source is
`lib/main.dart`; it reads `/api/v1/dashboard/live`, `/api/v1/alerts`, and
`/api/v1/dashboard/growth-analysis` and posts questions to
`/api/v1/agent/chat`.

## Run

Install Flutter, start the backend, then run from this directory:

```powershell
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

For a physical phone, use the computer's LAN IP and run the backend with
`--host 0.0.0.0`, for example:

```powershell
flutter run --dart-define=API_BASE_URL=http://192.168.1.20:8000
```

Only the `http` package is currently used by the app; device push-notification
registration/delivery is not implemented in this client. There is no Expo
application in a `mobile/` directory. The existing `test/widget_test.dart` is
still Flutter's generated counter-template test and refers to an obsolete
`MyApp`; replace it with app-specific widget tests before treating mobile tests
as passing.
