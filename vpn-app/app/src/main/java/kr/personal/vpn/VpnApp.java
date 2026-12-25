package kr.personal.vpn;

import android.app.Application;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.util.Log;

import com.wireguard.android.backend.GoBackend;
import com.wireguard.android.backend.Statistics;
import com.wireguard.android.backend.Tunnel;
import com.wireguard.config.Config;
import com.wireguard.crypto.Key;

import java.io.ByteArrayInputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** 터널을 화면 수명과 무관하게 보관한다. 터널 조작은 모두 io 스레드에서 한다. */
public class VpnApp extends Application {
    final ExecutorService io = Executors.newSingleThreadExecutor();
    private SharedPreferences prefs;
    private GoBackend backend;

    private final Tunnel tunnel = new Tunnel() {
        @Override public String getName() { return "personal"; }
        @Override public void onStateChange(State newState) {}
    };

    @Override public void onCreate() {
        super.onCreate();
        prefs = getSharedPreferences("vpn", MODE_PRIVATE);
        backend = new GoBackend(this);
        // 안드로이드 설정의 "항상 켜진 VPN"으로 시작된 경우
        GoBackend.setAlwaysOnCallback(() -> io.execute(() -> {
            try {
                connect();
            } catch (Exception e) {
                Log.e("PersonalVpn", "always-on start failed", e);
            }
        }));
    }

    boolean hasConfig() { return prefs.contains("config"); }

    Set<String> selectedApps() { return new HashSet<>(prefs.getStringSet("apps", Set.of())); }

    void saveApps(Set<String> apps) { prefs.edit().putStringSet("apps", new HashSet<>(apps)).apply(); }

    /** 설정을 검증한 뒤 저장한다. 잘못된 설정이면 예외를 던지고 기존 설정을 유지한다. */
    void importConfig(String text) throws Exception {
        Config config = parse(text);
        if (config.getPeers().isEmpty() || config.getPeers().get(0).getEndpoint().isEmpty()) {
            throw new IllegalArgumentException("서버 주소(Endpoint)가 없습니다");
        }
        prefs.edit().putString("config", text).apply();
    }

    void connect() throws Exception {
        String text = prefs.getString("config", null);
        if (text == null) throw new IllegalStateException("서버 설정이 없습니다");
        Set<String> selected = selectedApps();
        List<String> installed = new ArrayList<>();
        for (String pkg : selected) {
            try {
                getPackageManager().getPackageInfo(pkg, 0);
                installed.add(pkg);
            } catch (PackageManager.NameNotFoundException ignored) {
                // 삭제된 앱이 남아 있으면 터널 생성이 실패하므로 제외
            }
        }
        // 빈 목록은 "모든 앱"을 뜻하므로, 선택한 앱이 모두 삭제됐을 때 조용히 바뀌지 않게 한다
        if (!selected.isEmpty() && installed.isEmpty()) {
            throw new IllegalStateException("선택한 앱이 모두 삭제됐습니다. 앱을 다시 선택하세요");
        }
        backend.setState(tunnel, Tunnel.State.UP, parse(ConfigText.withApps(text, installed)));
    }

    void disconnect() throws Exception { backend.setState(tunnel, Tunnel.State.DOWN, null); }

    boolean isUp() { return backend.getState(tunnel) == Tunnel.State.UP; }

    /** {받은 바이트, 보낸 바이트, 마지막 서버 응답 시각(ms, 없으면 0)} */
    long[] stats() {
        Statistics s = backend.getStatistics(tunnel);
        long handshake = 0;
        for (Key key : s.peers()) {
            Statistics.PeerStats peer = s.peer(key);
            if (peer != null) handshake = Math.max(handshake, peer.latestHandshakeEpochMillis());
        }
        return new long[] {s.totalRx(), s.totalTx(), handshake};
    }

    private static Config parse(String text) throws Exception {
        return Config.parse(new ByteArrayInputStream(text.getBytes(StandardCharsets.UTF_8)));
    }
}
