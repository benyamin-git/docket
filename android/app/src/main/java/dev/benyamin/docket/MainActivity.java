package dev.benyamin.docket;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.window.OnBackInvokedDispatcher;

public final class MainActivity extends Activity {
    private static final String LAN_URL = "http://192.168.1.100:7413/";
    private static final String TAILNET_URL = "http://100.66.26.83:7413/";
    private static final long LOAD_TIMEOUT_MS = 10_000L;
    private static final String BACK_JS =
            "(function(){try{return window.docketBack ? window.docketBack() : false;}catch(e){return false;}})()";
    private static final String FOCUS_JS = "window.dispatchEvent(new Event('focus'))";

    private enum Stage { LAN, TAILNET }

    private WebView webView;
    private View offlineView;
    private View root;
    private final Handler watchdog = new Handler(Looper.getMainLooper());
    private Runnable watchdogTask;
    private Stage currentStage = Stage.LAN;
    private boolean loading;
    private boolean pageLoaded;
    private int loadToken;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        root = findViewById(R.id.root);
        offlineView = findViewById(R.id.offline);
        webView = findViewById(R.id.webview);

        Window window = getWindow();
        window.setDecorFitsSystemWindows(false);
        WindowInsetsController controller = window.getInsetsController();
        if (controller != null) {
            controller.setSystemBarsAppearance(0,
                    WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS
                            | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS);
        }
        root.setOnApplyWindowInsetsListener((view, insets) -> {
            Insets bars = insets.getInsets(
                    WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
            Insets ime = insets.getInsets(WindowInsets.Type.ime());
            view.setPadding(bars.left, bars.top, bars.right, Math.max(bars.bottom, ime.bottom));
            return WindowInsets.CONSUMED;
        });

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setSupportZoom(false);
        settings.setBuiltInZoomControls(false);
        settings.setDisplayZoomControls(false);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        webView.setBackgroundColor(Color.BLACK);
        if ((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0) {
            WebView.setWebContentsDebuggingEnabled(true);
        }
        webView.setWebViewClient(new Client());
        webView.setWebChromeClient(new WebChromeClient());

        ((Button) findViewById(R.id.retry)).setOnClickListener(v -> {
            webView.setVisibility(View.VISIBLE);
            offlineView.setVisibility(View.GONE);
            loadStage(Stage.LAN);
        });

        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::handleBack);
        }

        loadStage(Stage.LAN);
    }

    private void loadStage(Stage stage) {
        currentStage = stage;
        final int token = ++loadToken;
        loading = true;
        pageLoaded = false;
        if (watchdogTask != null) {
            watchdog.removeCallbacks(watchdogTask);
        }
        watchdogTask = () -> {
            if (token == loadToken && loading) {
                webView.stopLoading();
                advance();
            }
        };
        watchdog.postDelayed(watchdogTask, LOAD_TIMEOUT_MS);
        webView.loadUrl(currentUrl());
    }

    private void advance() {
        if (currentStage == Stage.LAN) {
            loadStage(Stage.TAILNET);
            return;
        }
        loading = false;
        pageLoaded = false;
        webView.setVisibility(View.GONE);
        offlineView.setVisibility(View.VISIBLE);
    }

    private String currentUrl() {
        return currentStage == Stage.LAN ? LAN_URL : TAILNET_URL;
    }

    private void handleBack() {
        if (offlineView.getVisibility() == View.VISIBLE || !pageLoaded) {
            finish();
            return;
        }
        webView.evaluateJavascript(BACK_JS, result -> {
            if (!"true".equals(result)) {
                finish();
            }
        });
    }

    @Override
    public void onBackPressed() {
        handleBack();
    }

    @Override
    protected void onResume() {
        super.onResume();
        webView.onResume();
        if (pageLoaded && webView.getVisibility() == View.VISIBLE) {
            webView.evaluateJavascript(FOCUS_JS, null);
        }
    }

    @Override
    protected void onPause() {
        webView.onPause();
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        if (watchdogTask != null) {
            watchdog.removeCallbacks(watchdogTask);
        }
        webView.destroy();
        super.onDestroy();
    }

    private void openExternally(Uri uri) {
        Intent intent = new Intent(Intent.ACTION_VIEW, uri);
        intent.setPackage("com.brave.browser");
        try {
            startActivity(intent);
        } catch (ActivityNotFoundException e) {
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, uri));
            } catch (ActivityNotFoundException ignored) {
                // No browser is installed.
            }
        }
    }

    private final class Client extends WebViewClient {
        @Override
        public void onPageFinished(WebView view, String url) {
            if (!loading || !currentUrl().equals(url)) {
                return;
            }
            loading = false;
            pageLoaded = true;
            if (watchdogTask != null) {
                watchdog.removeCallbacks(watchdogTask);
            }
            view.clearHistory();
            offlineView.setVisibility(View.GONE);
            webView.setVisibility(View.VISIBLE);
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
            if (!request.isForMainFrame()) {
                return;
            }
            if (!loading || !currentUrl().equals(request.getUrl().toString())) {
                return;
            }
            loading = false;
            if (watchdogTask != null) {
                watchdog.removeCallbacks(watchdogTask);
            }
            advance();
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            Uri uri = request.getUrl();
            String scheme = uri.getScheme();
            String host = uri.getHost();
            if ("http".equals(scheme) || "https".equals(scheme)) {
                if ("192.168.1.100".equals(host) || "100.66.26.83".equals(host)) {
                    return false;
                }
                openExternally(uri);
            }
            return true;
        }
    }
}
