package kr.personal.vpn;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.net.Uri;
import android.net.VpnService;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.format.Formatter;
import android.widget.Button;
import android.widget.TextView;
import android.widget.Toast;

import com.google.zxing.integration.android.IntentIntegrator;
import com.google.zxing.integration.android.IntentResult;
import com.wireguard.android.backend.BackendException;
import com.wireguard.config.BadConfigException;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;

public class MainActivity extends Activity {
    private static final int REQUEST_VPN = 1;
    private static final int REQUEST_FILE = 2;
    private static final int MAX_CONFIG_BYTES = 64 * 1024;
    /** WireGuard는 약 2분마다 다시 응답을 주고받으므로 3분 넘게 없으면 끊긴 것으로 본다. */
    private static final long HANDSHAKE_TIMEOUT_MS = 180_000;

    private interface Task { void run() throws Exception; }

    private final Handler ui = new Handler(Looper.getMainLooper());
    private final Runnable poll = this::refresh;
    private VpnApp app;
    private TextView status, detail;
    private Button toggle, apps;
    private boolean up, busy, visible;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        setContentView(R.layout.main);
        app = (VpnApp) getApplication();
        status = findViewById(R.id.status);
        detail = findViewById(R.id.detail);
        toggle = findViewById(R.id.toggle);
        apps = findViewById(R.id.apps);
        toggle.setOnClickListener(v -> onToggle());
        apps.setOnClickListener(v -> chooseApps());
        findViewById(R.id.scan).setOnClickListener(v -> new IntentIntegrator(this)
                .setDesiredBarcodeFormats(IntentIntegrator.QR_CODE)
                .setPrompt("서버 화면의 QR 코드를 비춰주세요")
                .setBeepEnabled(false)
                .setOrientationLocked(false)
                .initiateScan());
        findViewById(R.id.file).setOnClickListener(v -> openFile());
    }

    @Override protected void onStart() {
        super.onStart();
        visible = true;
        refresh();
    }

    @Override protected void onStop() {
        visible = false;
        ui.removeCallbacks(poll);
        super.onStop();
    }

    private void onToggle() {
        if (up) {
            run("끊는 중…", app::disconnect);
            return;
        }
        if (!app.hasConfig()) {
            toast("먼저 서버 설정을 불러오세요");
            return;
        }
        Intent permission = VpnService.prepare(this);
        if (permission == null) run("연결 중…", app::connect);
        else startActivityForResult(permission, REQUEST_VPN);
    }

    private void openFile() {
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
        try {
            startActivityForResult(intent, REQUEST_FILE);
        } catch (ActivityNotFoundException e) {
            toast("파일 선택 앱이 없습니다");
        }
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        if (request == REQUEST_VPN) {
            if (result == RESULT_OK) run("연결 중…", app::connect);
            else toast("VPN 권한을 허용해야 연결할 수 있습니다");
            return;
        }
        if (request == REQUEST_FILE) {
            if (result == RESULT_OK && data != null && data.getData() != null) {
                Uri uri = data.getData();
                importConfig(() -> read(uri));
            }
            return;
        }
        IntentResult qr = IntentIntegrator.parseActivityResult(request, result, data);
        if (qr != null && qr.getContents() != null) importConfig(qr::getContents);
    }

    private interface Source { String get() throws IOException; }

    private void importConfig(Source source) {
        run("설정 확인 중…", () -> {
            app.importConfig(source.get());
            if (app.isUp()) reconnect();
            ui.post(() -> toast("서버 설정을 저장했습니다"));
        });
    }

    private String read(Uri uri) throws IOException {
        try (InputStream in = getContentResolver().openInputStream(uri)) {
            if (in == null) throw new IOException("파일을 열 수 없습니다");
            byte[] buffer = new byte[MAX_CONFIG_BYTES + 1];
            int size = 0;
            int n;
            while (size < buffer.length && (n = in.read(buffer, size, buffer.length - size)) > 0) size += n;
            if (size > MAX_CONFIG_BYTES) throw new IOException("설정 파일이 아닙니다");
            return new String(buffer, 0, size, StandardCharsets.UTF_8);
        }
    }

    private void chooseApps() {
        PackageManager pm = getPackageManager();
        Intent launcher = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        Map<String, String> byLabel = new TreeMap<>();
        for (ResolveInfo info : pm.queryIntentActivities(launcher, 0)) {
            String pkg = info.activityInfo.packageName;
            if (pkg.equals(getPackageName())) continue;
            String label = info.loadLabel(pm).toString();
            String other = byLabel.get(label);
            if (other != null && !other.equals(pkg)) label += " (" + pkg + ")";
            byLabel.put(label, pkg);
        }
        String[] labels = byLabel.keySet().toArray(new String[0]);
        List<String> packages = new ArrayList<>(byLabel.values());
        Set<String> before = app.selectedApps();
        Set<String> selected = app.selectedApps();
        selected.retainAll(packages);
        boolean[] checked = new boolean[labels.length];
        for (int i = 0; i < checked.length; i++) checked[i] = selected.contains(packages.get(i));

        new AlertDialog.Builder(this)
                .setTitle("VPN을 사용할 앱")
                .setMultiChoiceItems(labels, checked, (d, i, on) -> {
                    if (on) selected.add(packages.get(i));
                    else selected.remove(packages.get(i));
                })
                .setPositiveButton("저장", (d, w) -> saveApps(before, selected))
                .setNeutralButton("모든 앱", (d, w) -> saveApps(before, Set.of()))
                .setNegativeButton("취소", null)
                .show();
    }

    private void saveApps(Set<String> before, Set<String> after) {
        if (before.equals(after)) return;
        run("적용 중…", () -> {
            app.saveApps(after);
            if (app.isUp()) reconnect();
        });
    }

    private void reconnect() throws Exception {
        app.disconnect();
        app.connect();
    }

    private void run(String message, Task task) {
        if (busy) return;
        busy = true;
        status.setText(message);
        detail.setText("");
        toggle.setEnabled(false);
        app.io.execute(() -> {
            String error = null;
            try {
                task.run();
            } catch (Exception e) {
                error = describe(e);
            }
            String result = error;
            ui.post(() -> {
                busy = false;
                if (isDestroyed()) return;
                if (result != null) {
                    new AlertDialog.Builder(this).setMessage(result).setPositiveButton("확인", null).show();
                }
                refresh();
            });
        });
    }

    private void refresh() {
        ui.removeCallbacks(poll);
        if (!visible || busy) return;
        app.io.execute(() -> {
            boolean nowUp = app.isUp();
            long[] stats = nowUp ? app.stats() : null;
            ui.post(() -> {
                if (!visible || busy) return;
                show(nowUp, stats);
                ui.removeCallbacks(poll);
                ui.postDelayed(poll, 2000);
            });
        });
    }

    private void show(boolean nowUp, long[] stats) {
        up = nowUp;
        toggle.setEnabled(true);
        toggle.setText(up ? "연결 끊기" : "연결하기");
        int count = app.selectedApps().size();
        apps.setText(count == 0 ? "VPN 사용 앱: 모든 앱" : "VPN 사용 앱: " + count + "개 선택됨");
        if (!up) {
            status.setText("연결 안 됨");
            detail.setText(app.hasConfig() ? "버튼을 누르면 연결합니다" : "서버 설정을 불러온 뒤 연결하세요");
            return;
        }
        // 터널이 켜졌어도 서버 응답이 없으면 연결된 것이 아니다
        boolean alive = stats[2] > 0 && System.currentTimeMillis() - stats[2] < HANDSHAKE_TIMEOUT_MS;
        status.setText(alive ? "연결됨" : "서버 응답 대기 중");
        detail.setText(alive
                ? "받음 " + Formatter.formatFileSize(this, stats[0]) + " · 보냄 " + Formatter.formatFileSize(this, stats[1])
                : "계속되면 서버가 켜져 있는지, 서버 방화벽에서 UDP 포트가 열려 있는지 확인하세요");
    }

    private static String describe(Exception e) {
        if (e instanceof BadConfigException) return "올바른 WireGuard 설정이 아닙니다";
        if (e instanceof BackendException) {
            switch (((BackendException) e).getReason()) {
                case VPN_NOT_AUTHORIZED: return "VPN 권한이 없습니다. 다시 연결을 눌러 허용하세요";
                case DNS_RESOLUTION_FAILURE: return "서버 주소를 찾을 수 없습니다. 인터넷 연결과 서버 주소를 확인하세요";
                default: return "VPN을 시작하지 못했습니다 (" + ((BackendException) e).getReason() + ")";
            }
        }
        return e.getMessage() != null ? e.getMessage() : e.getClass().getSimpleName();
    }

    private void toast(String message) { Toast.makeText(this, message, Toast.LENGTH_LONG).show(); }
}
