package mx.atril.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.MediaMetadata;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.os.Binder;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

/** Habla con la voz del teléfono y mantiene la notificación con sus controles. */
public class VozService extends Service {
    interface Oyente {
        void voz(String id, String evento, int indice);
        void voces(String json);
        void accion(String accion);
    }

    class Enlace extends Binder {
        VozService servicio() { return VozService.this; }
    }

    private static final String CANAL = "lectura";
    private final List<Runnable> pendientes = new ArrayList<>();
    private Oyente oyente;
    private TextToSpeech tts;
    private boolean lista, sonando;
    private long posicion, duracion;
    private MediaSession sesion;
    private PowerManager.WakeLock candado;
    private AudioFocusRequest foco;

    @Override
    public void onCreate() {
        super.onCreate();
        getSystemService(NotificationManager.class).createNotificationChannel(
                new NotificationChannel(CANAL, "Lectura en voz alta", NotificationManager.IMPORTANCE_LOW));

        sesion = new MediaSession(this, "Atril");
        sesion.setCallback(new MediaSession.Callback() {
            @Override public void onPlay() { pedir("play"); }
            @Override public void onPause() { pedir("pause"); }
            @Override public void onStop() { pedir("pause"); }
            @Override public void onSkipToNext() { pedir("capSiguiente"); }
            @Override public void onSkipToPrevious() { pedir("capAnterior"); }
            @Override public void onFastForward() { pedir("adelante"); }
            @Override public void onRewind() { pedir("atras"); }
            @Override public void onSeekTo(long ms) { pedir("ir:" + ms); }
            @Override public void onCustomAction(String accion, android.os.Bundle extras) { guardarIdea(); }
        });

        candado = getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "atril:voz");
        candado.setReferenceCounted(false);

        AudioAttributes atributos = new AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_MEDIA)
                .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build();
        foco = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
                .setAudioAttributes(atributos)
                .setWillPauseWhenDucked(true)
                .setOnAudioFocusChangeListener(c -> { if (c < 0) pedir("pause"); })
                .build();

        tts = new TextToSpeech(this, estado -> {
            if (estado != TextToSpeech.SUCCESS) return;
            tts.setAudioAttributes(atributos);
            tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                @Override public void onStart(String id) { avisar(id, "start", 0); }
                @Override public void onDone(String id) { avisar(id, "end", 0); }
                @Override public void onError(String id) { avisar(id, "error", 0); }
                @Override public void onRangeStart(String id, int ini, int fin, int cuadro) { avisar(id, "word", ini); }
            });
            // El aviso de inicio puede llegar antes de que "tts" quede asignado.
            new android.os.Handler(getMainLooper()).post(() -> {
                lista = true;
                enviarVoces();
                for (Runnable r : pendientes) r.run();
                pendientes.clear();
            });
        });
    }

    void escuchar(Oyente o) {
        oyente = o;
        if (lista) enviarVoces();
    }

    private void avisar(String id, String evento, int indice) {
        Oyente o = oyente;
        if (o != null) o.voz(id, evento, indice);
    }

    private void pedir(String accion) {
        if (oyente != null) oyente.accion(accion);
    }

    private void guardarIdea() {
        if (oyente == null) return;
        pedir("idea");
        android.widget.Toast.makeText(this, "Idea guardada", android.widget.Toast.LENGTH_SHORT).show();
    }

    private void enviarVoces() {
        if (oyente == null || tts.getVoices() == null) return;
        JSONArray lista = new JSONArray();
        for (Voice v : tts.getVoices()) {
            if (v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED)) continue;
            try {
                lista.put(new JSONObject()
                        .put("name", v.getName())
                        .put("lang", v.getLocale().toLanguageTag())
                        .put("localService", !v.isNetworkConnectionRequired()));
            } catch (JSONException ignorada) {
                // Una voz sin datos válidos no se ofrece.
            }
        }
        oyente.voces(lista.toString());
    }

    void hablar(String id, String texto, float velocidad, String voz) {
        if (!lista) {
            pendientes.add(() -> hablar(id, texto, velocidad, voz));
            return;
        }
        Voice elegida = null;
        if (tts.getVoices() != null) {
            for (Voice v : tts.getVoices()) if (v.getName().equals(voz)) elegida = v;
        }
        if (elegida != null) tts.setVoice(elegida);
        else tts.setLanguage(java.util.Locale.forLanguageTag("es-MX"));
        tts.setSpeechRate(velocidad);
        if (tts.speak(texto, TextToSpeech.QUEUE_ADD, null, id) != TextToSpeech.SUCCESS) avisar(id, "error", 0);
    }

    void callar() {
        pendientes.clear();
        if (lista) tts.stop();
    }

    /** Avance dentro del capítulo, en milisegundos; llega justo antes de estado(). */
    void progreso(long ms, long total) {
        posicion = ms;
        duracion = total;
    }

    void estado(boolean suena, String titulo, String capitulo) {
        AudioManager audio = getSystemService(AudioManager.class);
        if (suena && !sonando) {
            audio.requestAudioFocus(foco);
            candado.acquire(4 * 60 * 60 * 1000L);
        } else if (!suena && sonando && candado.isHeld()) {
            candado.release();
        }
        boolean yaVisible = sesion.isActive();
        if (!suena && !yaVisible) return;
        sonando = suena;
        sesion.setActive(true);
        sesion.setMetadata(new MediaMetadata.Builder()
                .putString(MediaMetadata.METADATA_KEY_TITLE, titulo)
                .putString(MediaMetadata.METADATA_KEY_ARTIST, capitulo)
                .putLong(MediaMetadata.METADATA_KEY_DURATION, duracion > 0 ? duracion : -1).build());
        // Android 13 o posterior dibuja los botones a partir de este estado.
        sesion.setPlaybackState(new PlaybackState.Builder()
                .setActions(PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PAUSE | PlaybackState.ACTION_PLAY_PAUSE
                        | PlaybackState.ACTION_SKIP_TO_NEXT | PlaybackState.ACTION_SKIP_TO_PREVIOUS
                        | PlaybackState.ACTION_REWIND | PlaybackState.ACTION_FAST_FORWARD
                        | PlaybackState.ACTION_SEEK_TO)
                .addCustomAction("idea", "Guardar idea", R.drawable.marca)
                .setState(suena ? PlaybackState.STATE_PLAYING : PlaybackState.STATE_PAUSED,
                        duracion > 0 ? posicion : PlaybackState.PLAYBACK_POSITION_UNKNOWN, 1f)
                .build());

        Notification n = notificacion(titulo, capitulo);
        // Se queda en primer plano también en pausa: así se puede reanudar con la pantalla apagada.
        if (Build.VERSION.SDK_INT >= 29) startForeground(1, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
        else startForeground(1, n);
    }

    private Notification.Action boton(int icono, String nombre, long accion) {
        // Botones para Android 12 o anterior.
        Intent i = new Intent(this, VozService.class).setAction(String.valueOf(accion));
        PendingIntent p = PendingIntent.getService(this, (int) accion, i, PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Action.Builder(android.graphics.drawable.Icon.createWithResource(this, icono), nombre, p).build();
    }

    private Notification notificacion(String titulo, String capitulo) {
        PendingIntent abrir = PendingIntent.getActivity(this, 0,
                new Intent(this, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Builder(this, CANAL)
                .setSmallIcon(android.R.drawable.ic_media_play)
                .setContentTitle(titulo)
                .setContentText(capitulo)
                .setContentIntent(abrir)
                .setOngoing(sonando)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .addAction(boton(android.R.drawable.ic_media_rew, "Atrás", PlaybackState.ACTION_REWIND))
                .addAction(sonando
                        ? boton(android.R.drawable.ic_media_pause, "Pausar", PlaybackState.ACTION_PAUSE)
                        : boton(android.R.drawable.ic_media_play, "Leer", PlaybackState.ACTION_PLAY))
                .addAction(boton(android.R.drawable.ic_media_ff, "Adelante", PlaybackState.ACTION_FAST_FORWARD))
                .addAction(new Notification.Action.Builder(
                        android.graphics.drawable.Icon.createWithResource(this, R.drawable.marca), "Guardar idea",
                        PendingIntent.getService(this, 1, new Intent(this, VozService.class).setAction("idea"),
                                PendingIntent.FLAG_IMMUTABLE)).build())
                .setStyle(new Notification.MediaStyle()
                        .setMediaSession(sesion.getSessionToken())
                        .setShowActionsInCompactView(0, 1, 2))
                .build();
    }

    @Override
    public int onStartCommand(Intent i, int flags, int startId) {
        String a = i == null ? null : i.getAction();
        if ("idea".equals(a)) guardarIdea();
        else if (String.valueOf(PlaybackState.ACTION_PLAY).equals(a)) pedir("play");
        else if (String.valueOf(PlaybackState.ACTION_PAUSE).equals(a)) pedir("pause");
        else if (String.valueOf(PlaybackState.ACTION_REWIND).equals(a)) pedir("atras");
        else if (String.valueOf(PlaybackState.ACTION_FAST_FORWARD).equals(a)) pedir("adelante");
        return START_NOT_STICKY;
    }

    @Override public IBinder onBind(Intent i) { return new Enlace(); }

    @Override
    public void onTaskRemoved(Intent raiz) {
        callar();
        stopForeground(STOP_FOREGROUND_REMOVE);
        stopSelf();
    }

    @Override
    public void onDestroy() {
        if (candado.isHeld()) candado.release();
        getSystemService(AudioManager.class).abandonAudioFocusRequest(foco);
        sesion.release();
        tts.shutdown();
        super.onDestroy();
    }
}
