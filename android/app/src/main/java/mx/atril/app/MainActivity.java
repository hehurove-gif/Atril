package mx.atril.app;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.ComponentName;
import android.content.Intent;
import android.content.ServiceConnection;
import android.database.Cursor;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.IBinder;
import android.provider.OpenableColumns;
import android.speech.tts.TextToSpeech;
import android.util.Base64;
import android.webkit.MimeTypeMap;
import android.text.InputType;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;

import androidx.webkit.WebViewCompat;
import androidx.webkit.WebViewFeature;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Date;
import java.util.List;
import java.util.Locale;

/** Muestra la versión publicada de Atril y la conecta con VozService. */
public class MainActivity extends Activity implements VozService.Oyente {
    private WebView web;
    private VozService voz;
    private ValueCallback<Uri[]> archivos;
    private String direccion;
    private Intent pendiente;
    private static final int MAXIMO = 40 * 1024 * 1024;

    private final ServiceConnection conexion = new ServiceConnection() {
        @Override
        public void onServiceConnected(ComponentName n, IBinder enlace) {
            voz = ((VozService.Enlace) enlace).servicio();
            direccion = getPreferences(MODE_PRIVATE).getString("direccion", null);
            if (direccion == null) pedirDireccion();
            else abrir();
        }

        @Override public void onServiceDisconnected(ComponentName n) { voz = null; }
    };

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        // Al recrear la actividad no se vuelve a importar lo ya compartido.
        if (b == null) pendiente = getIntent();
        web = new WebView(this);
        web.setFitsSystemWindows(true);
        setContentView(web);
        // Sin esto, Android puede frenar la página cuando la pantalla se apaga.
        web.setRendererPriorityPolicy(WebView.RENDERER_PRIORITY_IMPORTANT, false);

        WebSettings ajustes = web.getSettings();
        ajustes.setJavaScriptEnabled(true);
        ajustes.setDomStorageEnabled(true);
        ajustes.setDatabaseEnabled(true);

        web.addJavascriptInterface(new Puente(), "AtrilNativo");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                if (r.getUrl().getHost() != null && r.getUrl().getHost().equals(Uri.parse(direccion).getHost())) return false;
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, r.getUrl()));
                } catch (ActivityNotFoundException ignorada) {
                    // No hay con qué abrir el enlace.
                }
                return true;
            }

            @Override
            public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (r.isForMainFrame()) pedirDireccion();
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> respuesta, FileChooserParams p) {
                if (archivos != null) archivos.onReceiveValue(null);
                archivos = respuesta;
                Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT)
                        .addCategory(Intent.CATEGORY_OPENABLE)
                        .setType("*/*")
                        .putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                startActivityForResult(i, 1);
                return true;
            }
        });

        if (Build.VERSION.SDK_INT >= 33) requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 2);

        Intent servicio = new Intent(this, VozService.class);
        startService(servicio);
        bindService(servicio, conexion, BIND_AUTO_CREATE);
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        pendiente = i;
        js("recibir()");
    }

    @Override
    protected void onResume() {
        super.onResume();
        // Por si se instalaron voces mientras Atril estaba en segundo plano.
        if (voz != null) voz.escuchar(this);
    }

    /** Lo que llegó desde "Compartir" o "Abrir con", en JSON; null si no hay nada. */
    @SuppressWarnings("deprecation")
    private synchronized String leerCompartido() {
        Intent i = pendiente;
        pendiente = null;
        if (i == null || (i.getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) != 0) return null;
        boolean enviar = Intent.ACTION_SEND.equals(i.getAction());
        if (!enviar && !Intent.ACTION_VIEW.equals(i.getAction())) return null;
        Uri uri = enviar ? (Uri) i.getParcelableExtra(Intent.EXTRA_STREAM) : i.getData();
        try {
            JSONObject r = new JSONObject();
            byte[] datos;
            String nombre;
            if (uri != null) {
                // Solo contenido que otra app ofrece; nunca rutas de archivos propios.
                if (!"content".equals(uri.getScheme())) return null;
                nombre = nombreDe(uri);
                try (InputStream in = getContentResolver().openInputStream(uri)) {
                    datos = leerHasta(in, MAXIMO);
                }
                if (datos == null) return r.put("error", "Ese archivo pesa más de 40 MB.").toString();
            } else {
                CharSequence texto = i.getCharSequenceExtra(Intent.EXTRA_TEXT);
                if (texto == null) return null;
                String limpio = texto.toString().trim();
                if (limpio.isEmpty()) return null;
                nombre = limpio.split("\n", 2)[0];
                nombre = nombre.substring(0, Math.min(40, nombre.length())).replaceAll("[\\/]", " ").trim()
                        + " (" + new SimpleDateFormat("dd-MM HH.mm.ss", Locale.ROOT).format(new Date()) + ").txt";
                datos = limpio.getBytes(StandardCharsets.UTF_8);
            }
            return r.put("nombre", nombre).put("datos", Base64.encodeToString(datos, Base64.NO_WRAP)).toString();
        } catch (IOException | JSONException | SecurityException e) {
            return "{\"error\":\"No se pudo leer lo que compartiste.\"}";
        }
    }

    private String nombreDe(Uri uri) {
        String nombre = null;
        try (Cursor c = getContentResolver().query(uri, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst()) nombre = c.getString(0);
        }
        if (nombre == null) nombre = "Compartido";
        // Atril reconoce el formato por la extensión.
        if (!nombre.matches("(?i).+\\.(pdf|epub|docx|txt|md|html?)")) {
            String ext = MimeTypeMap.getSingleton().getExtensionFromMimeType(getContentResolver().getType(uri));
            if (ext != null) nombre += "." + ext;
        }
        return nombre;
    }

    private static byte[] leerHasta(InputStream in, int maximo) throws IOException {
        if (in == null) throw new IOException("sin datos");
        ByteArrayOutputStream salida = new ByteArrayOutputStream();
        byte[] trozo = new byte[65536];
        for (int n; (n = in.read(trozo)) > 0; ) {
            if (salida.size() + n > maximo) return null;
            salida.write(trozo, 0, n);
        }
        return salida.toByteArray();
    }

    private void abrir() {
        voz.escuchar(this);
        if (!WebViewFeature.isFeatureSupported(WebViewFeature.DOCUMENT_START_SCRIPT)) {
            new AlertDialog.Builder(this).setMessage("Actualiza «Android System WebView» en Play Store.").show();
            return;
        }
        Uri u = Uri.parse(direccion);
        try (InputStream in = getAssets().open("puente.js")) {
            WebViewCompat.addDocumentStartJavaScript(web, leer(in),
                    Collections.singleton(u.getScheme() + "://" + u.getAuthority()));
        } catch (IOException e) {
            throw new IllegalStateException(e);
        }
        web.loadUrl(direccion);
    }

    private static String leer(InputStream in) throws IOException {
        ByteArrayOutputStream salida = new ByteArrayOutputStream();
        byte[] trozo = new byte[4096];
        for (int n; (n = in.read(trozo)) > 0; ) salida.write(trozo, 0, n);
        return new String(salida.toByteArray(), StandardCharsets.UTF_8);
    }

    private void pedirDireccion() {
        EditText campo = new EditText(this);
        campo.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        campo.setHint("atril.tu-cuenta.workers.dev");
        if (direccion != null) campo.setText(direccion);
        new AlertDialog.Builder(this)
                .setTitle("Dirección de tu Atril")
                .setView(campo)
                .setCancelable(false)
                .setPositiveButton("Abrir", (d, w) -> {
                    String t = campo.getText().toString().trim().replaceFirst("^https?://", "");
                    if (t.isEmpty()) {
                        pedirDireccion();
                        return;
                    }
                    getPreferences(MODE_PRIVATE).edit().putString("direccion", "https://" + t).apply();
                    // Se reinicia para registrar el puente con la dirección nueva.
                    recreate();
                })
                .show();
    }

    private class Puente {
        @JavascriptInterface public String compartido() { return leerCompartido(); }

        @JavascriptInterface public void compartir(String texto) {
            runOnUiThread(() -> startActivity(Intent.createChooser(
                    new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, texto), null)));
        }

        @JavascriptInterface public void instalarVoces() {
            runOnUiThread(() -> {
                try {
                    startActivity(new Intent("com.android.settings.TTS_SETTINGS"));
                } catch (ActivityNotFoundException sinAjustes) {
                    try {
                        startActivity(new Intent(TextToSpeech.Engine.ACTION_INSTALL_TTS_DATA));
                    } catch (ActivityNotFoundException ignorada) {
                        // El teléfono no ofrece instalar voces.
                    }
                }
            });
        }

        @JavascriptInterface public void hablar(String id, String texto, double velocidad, String nombre) {
            runOnUiThread(() -> { if (voz != null) voz.hablar(id, texto, (float) velocidad, nombre); });
        }

        @JavascriptInterface public void callar() {
            runOnUiThread(() -> { if (voz != null) voz.callar(); });
        }

        @JavascriptInterface public void estado(boolean suena, String titulo, String capitulo) {
            runOnUiThread(() -> { if (voz != null) voz.estado(suena, titulo, capitulo); });
        }

        @JavascriptInterface public void progreso(double posicion, double duracion) {
            runOnUiThread(() -> { if (voz != null) voz.progreso((long) posicion, (long) duracion); });
        }

        @JavascriptInterface public void listo() {
            runOnUiThread(() -> { if (voz != null) voz.escuchar(MainActivity.this); });
        }
    }

    private void js(String codigo) {
        runOnUiThread(() -> web.evaluateJavascript("window.__atril&&window.__atril." + codigo, null));
    }

    @Override public void voz(String id, String evento, int indice) {
        js("voz(" + JSONObject.quote(id) + "," + JSONObject.quote(evento) + "," + indice + ")");
    }

    @Override public void voces(String json) { js("voces(" + json + ")"); }

    @Override public void accion(String accion) { js("accion(" + JSONObject.quote(accion) + ")"); }

    @Override
    protected void onActivityResult(int pedido, int resultado, Intent datos) {
        if (pedido != 1 || archivos == null) return;
        List<Uri> elegidos = new ArrayList<>();
        if (resultado == RESULT_OK && datos != null) {
            if (datos.getClipData() != null) {
                for (int k = 0; k < datos.getClipData().getItemCount(); k++) elegidos.add(datos.getClipData().getItemAt(k).getUri());
            } else if (datos.getData() != null) {
                elegidos.add(datos.getData());
            }
        }
        archivos.onReceiveValue(elegidos.toArray(new Uri[0]));
        archivos = null;
    }

    // Atrás deja la app en segundo plano sin cortar la lectura.
    @SuppressWarnings("deprecation")
    @Override public void onBackPressed() { moveTaskToBack(true); }

    @Override
    protected void onDestroy() {
        if (voz != null) {
            voz.escuchar(null);
            voz.callar();
            if (isFinishing()) voz.stopSelf();
        }
        unbindService(conexion);
        web.destroy();
        super.onDestroy();
    }
}
