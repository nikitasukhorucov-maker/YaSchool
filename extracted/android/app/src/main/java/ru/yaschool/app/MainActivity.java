package ru.yaschool.app;

import android.app.Activity;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.Manifest;
import android.content.pm.PackageManager;
import android.webkit.JavascriptInterface;
import android.os.Build;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.view.inputmethod.InputMethodManager;
import android.webkit.WebChromeClient;
import android.webkit.SslErrorHandler;
import android.net.http.SslError;
import android.webkit.CookieManager;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.Spinner;
import android.widget.ArrayAdapter;
import android.widget.TextView;
import android.widget.Toast;

import java.net.URI;
import java.net.URISyntaxException;

public class MainActivity extends Activity {
    private static final String PREFS = "yaschool_settings";
    private static final String KEY_URL = "server_url";
    private static final String KEY_REGION = "selected_region";
    // Public free demo endpoint; schools can replace it with their own HTTPS server.
    private static final String DEFAULT_SERVER_URL = "https://yaschool-demo.onrender.com";
    private static final String[] REGIONS = {
        "Республика Адыгея","Республика Алтай","Республика Башкортостан","Республика Бурятия","Республика Дагестан","Республика Ингушетия","Кабардино-Балкарская Республика","Республика Калмыкия","Карачаево-Черкесская Республика","Республика Карелия","Республика Коми","Республика Крым","Республика Марий Эл","Республика Мордовия","Республика Саха (Якутия)","Республика Северная Осетия — Алания","Республика Татарстан","Республика Тыва","Удмуртская Республика","Республика Хакасия","Чеченская Республика","Чувашская Республика","Алтайский край","Краснодарский край","Красноярский край","Приморский край","Ставропольский край","Хабаровский край","Амурская область","Архангельская область","Астраханская область","Белгородская область","Брянская область","Владимирская область","Волгоградская область","Вологодская область","Воронежская область","Запорожская область","Ивановская область","Иркутская область","Калининградская область","Калужская область","Камчатский край","Кемеровская область — Кузбасс","Кировская область","Костромская область","Курганская область","Курская область","Ленинградская область","Липецкая область","Магаданская область","Московская область","Мурманская область","Нижегородская область","Новгородская область","Новосибирская область","Омская область","Оренбургская область","Орловская область","Пензенская область","Пермский край","Псковская область","Ростовская область","Рязанская область","Самарская область","Саратовская область","Сахалинская область","Свердловская область","Смоленская область","Тамбовская область","Тверская область","Томская область","Тульская область","Тюменская область","Ульяновская область","Херсонская область","Челябинская область","Ярославская область","Москва","Санкт-Петербург","Севастополь","Еврейская автономная область","Ненецкий автономный округ","Ханты-Мансийский автономный округ — Югра","Чукотский автономный округ","Ямало-Ненецкий автономный округ"
    };
    private WebView webView;
    private TextView connectionStatus;
    private LinearLayout root;
    private static final String CHANNEL_ID = "yaschool_grades";
    private static final String OFFLINE_ARCHIVE = "yaschool_offline.mht";
    private boolean loadingOfflineArchive = false;
    private String serverHost;
    private int serverPort = -1;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        createNotificationChannel();
        requestNotificationPermission();
        String saved = getSharedPreferences(PREFS, MODE_PRIVATE).getString(KEY_URL, "");
        if (saved.isEmpty()) showSetup(DEFAULT_SERVER_URL);
        else openSchool(saved);
    }

    private String normalizeAndValidate(String raw) throws URISyntaxException {
        String value = raw.trim();
        URI uri = new URI(value);
        if (!"https".equalsIgnoreCase(uri.getScheme()) ||
            uri.getHost() == null || uri.getHost().isEmpty() ||
            uri.getUserInfo() != null || uri.getFragment() != null ||
            uri.getQuery() != null) {
            throw new URISyntaxException(value, "Требуется HTTPS-адрес без логина, пароля, параметров и якоря");
        }
        String path = uri.getPath();
        if (path != null && !path.isEmpty() && !"/".equals(path)) {
            throw new URISyntaxException(value, "Укажите корневой адрес сервера");
        }
        return "https://" + uri.getHost().toLowerCase() +
            (uri.getPort() == -1 || uri.getPort() == 443 ? "" : ":" + uri.getPort());
    }

    private int dp(float value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private void showSetup(String current) {
        android.widget.ScrollView scroll = new android.widget.ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setBackgroundColor(Color.rgb(15, 23, 42));

        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(24), dp(28), dp(24), dp(24));
        root.setGravity(Gravity.CENTER_HORIZONTAL);
        scroll.addView(root, new android.widget.ScrollView.LayoutParams(-1, -2));

        TextView title = new TextView(this);
        title.setText("YaSchool");
        title.setTextSize(30);
        title.setTypeface(null, android.graphics.Typeface.BOLD);
        title.setTextColor(Color.rgb(241, 245, 249));
        title.setGravity(Gravity.CENTER);
        root.addView(title, new LinearLayout.LayoutParams(-1, -2));

        TextView subtitle = new TextView(this);
        subtitle.setText("Электронная школа");
        subtitle.setTextSize(14);
        subtitle.setTextColor(Color.rgb(148, 163, 184));
        subtitle.setGravity(Gravity.CENTER);
        subtitle.setPadding(0, dp(4), 0, dp(20));
        root.addView(subtitle);

        TextView info = new TextView(this);
        info.setText("Подключение к школьному серверу\nВведите HTTPS-адрес, который предоставила администрация школы.");
        info.setTextSize(16);
        info.setTextColor(Color.rgb(203, 213, 225));
        info.setPadding(0, dp(12), 0, dp(18));
        root.addView(info);

        TextView regionLabel = new TextView(this);
        regionLabel.setText("Регион России");
        regionLabel.setTextSize(14);
        regionLabel.setTextColor(Color.rgb(226, 232, 240));
        regionLabel.setPadding(0, dp(8), 0, dp(6));
        root.addView(regionLabel);

        Spinner regionPicker = new Spinner(this);
        ArrayAdapter<String> regionAdapter = new ArrayAdapter<>(this,
            android.R.layout.simple_spinner_item, REGIONS);
        regionAdapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        regionPicker.setAdapter(regionAdapter);
        String selectedRegion = getSharedPreferences(PREFS, MODE_PRIVATE).getString(KEY_REGION, "Москва");
        for (int i = 0; i < REGIONS.length; i++) {
            if (REGIONS[i].equals(selectedRegion)) { regionPicker.setSelection(i); break; }
        }
        root.addView(regionPicker, new LinearLayout.LayoutParams(-1, dp(52)));

        TextView regionNote = new TextView(this);
        regionNote.setText("Выбор региона сохраняется в настройках. Сейчас используется общий сервер; отдельные региональные серверы подключаются только после их реального развёртывания.");
        regionNote.setTextSize(12);
        regionNote.setTextColor(Color.rgb(148, 163, 184));
        regionNote.setPadding(0, dp(6), 0, dp(16));
        root.addView(regionNote);

        TextView addressLabel = new TextView(this);
        addressLabel.setText("Адрес школьного сервера");
        addressLabel.setTextSize(14);
        addressLabel.setTextColor(Color.rgb(226, 232, 240));
        addressLabel.setPadding(0, dp(4), 0, dp(6));
        root.addView(addressLabel);

        EditText address = new EditText(this);
        address.setSingleLine(true);
        address.setTextSize(15);
        address.setHint("https://school.example.org");
        address.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_URI);
        address.setImeOptions(android.view.inputmethod.EditorInfo.IME_ACTION_GO);
        address.setText(current);
        address.setSelectAllOnFocus(false);
        root.addView(address, new LinearLayout.LayoutParams(-1, dp(54)));

        Button connect = new Button(this);
        connect.setText("Подключиться");
        connect.setAllCaps(false);
        LinearLayout.LayoutParams buttonParams = new LinearLayout.LayoutParams(-1, dp(52));
        buttonParams.topMargin = dp(18);
        root.addView(connect, buttonParams);

        TextView note = new TextView(this);
        note.setText("Защита соединения включена: адреса без HTTPS и сертификаты с ошибками не принимаются.");
        note.setTextSize(12);
        note.setTextColor(Color.rgb(148, 163, 184));
        note.setPadding(0, dp(18), 0, dp(8));
        root.addView(note);

        setContentView(scroll);

        connect.setOnClickListener(v -> {
            try {
                String value = normalizeAndValidate(address.getText().toString());
                getSharedPreferences(PREFS, MODE_PRIVATE).edit()
                    .putString(KEY_URL, value)
                    .putString(KEY_REGION, String.valueOf(regionPicker.getSelectedItem()))
                    .apply();
                ((InputMethodManager)getSystemService(Context.INPUT_METHOD_SERVICE))
                    .hideSoftInputFromWindow(address.getWindowToken(), 0);
                openSchool(value);
            } catch (Exception ex) {
                address.setError("Введите корректный HTTPS-адрес сервера");
                Toast.makeText(this, "Проверьте адрес сервера: нужен полный HTTPS-адрес без дополнительных параметров.", Toast.LENGTH_LONG).show();
            }
        });
    }

    private void createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel channel = new NotificationChannel(CHANNEL_ID, "Оценки и школьные события", NotificationManager.IMPORTANCE_DEFAULT);
            channel.setDescription("Уведомления о новых и изменённых оценках");
            NotificationManager manager = getSystemService(NotificationManager.class);
            if (manager != null) manager.createNotificationChannel(channel);
        }
    }

    private void requestNotificationPermission() {
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 7101);
        }
    }

    private void showGradeNotification(String title, String body) {
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return;
        android.app.PendingIntent pending = android.app.PendingIntent.getActivity(this, 0,
            new Intent(this, MainActivity.class), android.app.PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 23 ? android.app.PendingIntent.FLAG_IMMUTABLE : 0));
        Notification.Builder builder = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CHANNEL_ID) : new Notification.Builder(this);
        builder.setSmallIcon(R.drawable.ic_yaschool).setContentTitle(title).setContentText(body)
            .setStyle(new Notification.BigTextStyle().bigText(body)).setAutoCancel(true).setContentIntent(pending);
        NotificationManager manager = (NotificationManager)getSystemService(NOTIFICATION_SERVICE);
        if (manager != null) manager.notify((int)(System.currentTimeMillis() & 0x7fffffff), builder.build());
    }

    private final class GradeNotificationBridge {
        @JavascriptInterface public void saveOfflineCopy() {
            runOnUiThread(() -> {
                if (webView != null && !loadingOfflineArchive) {
                    webView.saveWebArchive(new java.io.File(getFilesDir(), OFFLINE_ARCHIVE).getAbsolutePath(), false, path -> {});
                }
            });
        }
        @JavascriptInterface public void notifyGrade(String title, String body) {
            runOnUiThread(() -> showGradeNotification(
                title == null ? "Новое уведомление YaSchool" : title.substring(0, Math.min(100, title.length())),
                body == null ? "Проверь школьный дневник." : body.substring(0, Math.min(240, body.length()))));
        }
    }

    private void installGradeNotificationPolling(WebView view) {
        String script = "(function(){if(window.__yaGradePoll)return;window.__yaGradePoll=true;var run=async function(){try{var token=localStorage.getItem('yaschool-auth-token');if(!token)return;var r=await fetch('/api/notifications',{headers:{'Authorization':'Bearer '+token}});if(!r.ok)return;var d=await r.json();var rows=d.rows||[];var key='yaschool-native-notice';var last=Number(localStorage.getItem(key)||0);var fresh=rows.filter(function(n){return Number(n.id)>last&&/оценк/i.test(n.title||'')}).sort(function(a,b){return Number(a.id)-Number(b.id)});fresh.forEach(function(n){if(window.YaSchoolNative)YaSchoolNative.notifyGrade(n.title,n.body)});if(rows.length){var max=Math.max.apply(null,rows.map(function(n){return Number(n.id)||0}));if(max>last)localStorage.setItem(key,String(max));}}catch(e){}};run();setInterval(run,45000);})();";
        view.evaluateJavascript(script, null);
        view.evaluateJavascript("if(!window.__yaOfflineSave){window.__yaOfflineSave=true;setInterval(function(){try{if(window.YaSchoolNative)YaSchoolNative.saveOfflineCopy()}catch(e){}},60000)}", null);
    }

    private void openSchool(String url) {
        try {
            String normalized = normalizeAndValidate(url);
            URI uri = new URI(normalized);
            serverHost = uri.getHost();
            serverPort = uri.getPort();
            showWebShell(normalized);
        } catch (Exception ex) {
            getSharedPreferences(PREFS, MODE_PRIVATE).edit().remove(KEY_URL).apply();
            showSetup(url);
        }
    }

    private void showWebShell(String url) {
        LinearLayout shell = new LinearLayout(this);
        shell.setOrientation(LinearLayout.VERTICAL);

        LinearLayout toolbar = new LinearLayout(this);
        toolbar.setGravity(Gravity.CENTER_VERTICAL);
        toolbar.setPadding(8, 4, 8, 4);
        toolbar.setBackgroundColor(Color.rgb(30, 45, 80));

        TextView title = new TextView(this);
        title.setText("YaSchool");
        title.setTextColor(Color.WHITE);
        title.setTextSize(19);
        title.setPadding(8, 0, 8, 0);
        toolbar.addView(title, new LinearLayout.LayoutParams(0, -2, 1));

        Button reload = new Button(this);
        reload.setText("Обновить");
        toolbar.addView(reload);

        Button change = new Button(this);
        change.setText("Сервер");
        toolbar.addView(change);

        shell.addView(toolbar, new LinearLayout.LayoutParams(-1, -2));

        connectionStatus = new TextView(this);
        connectionStatus.setTextColor(Color.WHITE);
        connectionStatus.setTextSize(13);
        connectionStatus.setPadding(dp(14), dp(8), dp(14), dp(8));
        connectionStatus.setBackgroundColor(Color.rgb(45, 55, 75));
        connectionStatus.setVisibility(android.view.View.GONE);
        shell.addView(connectionStatus, new LinearLayout.LayoutParams(-1, -2));

        webView = new WebView(this);
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true); // YaSchool's current UI requires JavaScript.
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        settings.setSupportMultipleWindows(false);
        if (android.os.Build.VERSION.SDK_INT >= 26) {
            settings.setSafeBrowsingEnabled(true);
        }
        CookieManager.getInstance().setAcceptThirdPartyCookies(webView, false);
        WebView.setWebContentsDebuggingEnabled(false);
        webView.setWebChromeClient(new WebChromeClient());
        webView.addJavascriptInterface(new GradeNotificationBridge(), "YaSchoolNative");
        webView.setWebViewClient(new WebViewClient() {
            private boolean routeUrl(Uri target) {
                String scheme = target.getScheme();
                if (scheme == null) return true;
                // Only the configured HTTPS origin is allowed inside the WebView.
                if (!"https".equalsIgnoreCase(scheme)) {
                    // Permit common user-initiated external actions, never load them in WebView.
                    if ("mailto".equalsIgnoreCase(scheme) || "tel".equalsIgnoreCase(scheme)) {
                        try {
                            startActivity(new Intent(Intent.ACTION_VIEW, target));
                        } catch (Exception ignored) {
                            Toast.makeText(MainActivity.this, "Нет приложения для этого действия", Toast.LENGTH_SHORT).show();
                        }
                    }
                    return true;
                }
                boolean sameHost = serverHost != null &&
                    serverHost.equalsIgnoreCase(target.getHost()) &&
                    (serverPort == target.getPort() || (serverPort == -1 && (target.getPort() == -1 || target.getPort() == 443)));
                if (sameHost) return false;
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, target));
                } catch (Exception ignored) {
                    Toast.makeText(MainActivity.this, "Не удалось открыть внешнюю ссылку", Toast.LENGTH_SHORT).show();
                }
                return true;
            }

            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return routeUrl(request.getUrl());
            }

            @Override public boolean shouldOverrideUrlLoading(WebView view, String url) {
                return routeUrl(Uri.parse(url));
            }

            @Override public void onPageStarted(WebView view, String pageUrl, android.graphics.Bitmap favicon) {
                if (connectionStatus != null) {
                    connectionStatus.setText("Подключаемся к школьному серверу…");
                    connectionStatus.setVisibility(android.view.View.VISIBLE);
                }
            }

            @Override public void onPageFinished(WebView view, String pageUrl) {
                if (connectionStatus != null) connectionStatus.setVisibility(android.view.View.GONE);
                if (pageUrl != null && pageUrl.startsWith("https://") && !loadingOfflineArchive) {
                    view.saveWebArchive(new java.io.File(getFilesDir(), OFFLINE_ARCHIVE).getAbsolutePath(), false, path -> {});
                    installGradeNotificationPolling(view);
                }
            }

            @Override public void onReceivedError(WebView view, WebResourceRequest request, android.webkit.WebResourceError error) {
                if (request.isForMainFrame()) {
                    java.io.File archive = new java.io.File(getFilesDir(), OFFLINE_ARCHIVE);
                    if (archive.exists() && !loadingOfflineArchive) {
                        loadingOfflineArchive = true;
                        if (connectionStatus != null) {
                            connectionStatus.setText("Нет интернета. Открываем последнюю сохранённую версию; новые данные пока недоступны.");
                            connectionStatus.setVisibility(android.view.View.VISIBLE);
                        }
                        view.getSettings().setAllowFileAccess(true);
                        view.loadUrl("file://" + archive.getAbsolutePath());
                    } else if (connectionStatus != null) {
                        connectionStatus.setText("Не удалось загрузить YaSchool. Проверь интернет и нажми «Обновить».");
                        connectionStatus.setVisibility(android.view.View.VISIBLE);
                    }
                }
            }

            @Override public void onReceivedHttpError(WebView view, WebResourceRequest request, android.webkit.WebResourceResponse response) {
                if (request.isForMainFrame() && response.getStatusCode() >= 500 && connectionStatus != null) {
                    connectionStatus.setText("Сервер временно не отвечает (" + response.getStatusCode() + "). Попробуй обновить страницу позже.");
                    connectionStatus.setVisibility(android.view.View.VISIBLE);
                }
            }

            @Override public void onReceivedSslError(WebView view, SslErrorHandler handler, SslError error) {
                // Never let users bypass certificate validation.
                handler.cancel();
                Toast.makeText(MainActivity.this, "Ошибка сертификата HTTPS. Подключение отменено.", Toast.LENGTH_LONG).show();
            }
        });
        shell.addView(webView, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(shell);

        reload.setOnClickListener(v -> {
            if (connectionStatus != null) {
                connectionStatus.setText("Повторная попытка подключения…");
                connectionStatus.setVisibility(android.view.View.VISIBLE);
            }
            if (loadingOfflineArchive) {
                loadingOfflineArchive = false;
                webView.loadUrl(getSharedPreferences(PREFS, MODE_PRIVATE).getString(KEY_URL, DEFAULT_SERVER_URL));
            } else {
                webView.reload();
            }
        });
        change.setOnClickListener(v -> {
            getSharedPreferences(PREFS, MODE_PRIVATE).edit().remove(KEY_URL).apply();
            if (webView != null) webView.destroy();
            webView = null;
            connectionStatus = null;
            showSetup(url);
        });
        webView.loadUrl(url);
    }

    @Override public void onBackPressed() {
        if (webView != null && webView.canGoBack()) webView.goBack();
        else super.onBackPressed();
    }

    @Override protected void onDestroy() {
        if (webView != null) {
            webView.stopLoading();
            webView.destroy();
            webView = null;
            connectionStatus = null;
        }
        super.onDestroy();
    }
}
