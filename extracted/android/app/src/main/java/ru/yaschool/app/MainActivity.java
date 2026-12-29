package ru.yaschool.app;

import android.app.Activity;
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
    private LinearLayout root;
    private String serverHost;
    private int serverPort = -1;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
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

    private void showSetup(String current) {
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(40, 56, 40, 36);
        root.setBackgroundColor(Color.rgb(247, 248, 252));

        TextView title = new TextView(this);
        title.setText("YaSchool");
        title.setTextSize(30);
        title.setTextColor(Color.rgb(30, 45, 80));
        title.setGravity(Gravity.CENTER);
        root.addView(title, new LinearLayout.LayoutParams(-1, -2));

        TextView info = new TextView(this);
        info.setText("Подключение к школьному серверу\n\nВведите HTTPS-адрес YaSchool. Адрес должен выдать администратор школы.");
        info.setTextSize(16);
        info.setTextColor(Color.DKGRAY);
        info.setPadding(0, 28, 0, 20);
        root.addView(info);

        TextView regionLabel = new TextView(this);
        regionLabel.setText("Регион России");
        regionLabel.setTextSize(15);
        regionLabel.setTextColor(Color.DKGRAY);
        regionLabel.setPadding(0, 12, 0, 4);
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
        root.addView(regionPicker, new LinearLayout.LayoutParams(-1, -2));

        TextView regionNote = new TextView(this);
        regionNote.setText("Сейчас используется общий сервер YaSchool. Отдельные региональные серверы будут подключаться после их официального развёртывания.");
        regionNote.setTextSize(12);
        regionNote.setTextColor(Color.GRAY);
        regionNote.setPadding(0, 4, 0, 12);
        root.addView(regionNote);

        EditText address = new EditText(this);
        address.setSingleLine(true);
        address.setHint("https://school.example.org");
        address.setInputType(android.text.InputType.TYPE_TEXT_VARIATION_URI);
        address.setText(current);
        root.addView(address, new LinearLayout.LayoutParams(-1, -2));

        Button connect = new Button(this);
        connect.setText("Подключиться");
        root.addView(connect, new LinearLayout.LayoutParams(-1, -2));

        TextView note = new TextView(this);
        note.setText("Без HTTPS подключение запрещено. Не вводите адрес неизвестного сервера.");
        note.setTextSize(13);
        note.setTextColor(Color.GRAY);
        note.setPadding(0, 24, 0, 0);
        root.addView(note);
        setContentView(root);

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
                Toast.makeText(this, "Проверьте адрес. Нужен полный HTTPS-адрес сервера.", Toast.LENGTH_LONG).show();
            }
        });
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

            @Override public void onReceivedSslError(WebView view, SslErrorHandler handler, SslError error) {
                // Never let users bypass certificate validation.
                handler.cancel();
                Toast.makeText(MainActivity.this, "Ошибка сертификата HTTPS. Подключение отменено.", Toast.LENGTH_LONG).show();
            }
        });
        shell.addView(webView, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(shell);

        reload.setOnClickListener(v -> webView.reload());
        change.setOnClickListener(v -> {
            getSharedPreferences(PREFS, MODE_PRIVATE).edit().remove(KEY_URL).apply();
            if (webView != null) webView.destroy();
            webView = null;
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
        }
        super.onDestroy();
    }
}
