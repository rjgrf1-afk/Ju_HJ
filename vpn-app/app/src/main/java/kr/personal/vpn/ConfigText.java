package kr.personal.vpn;

import java.util.Collection;
import java.util.Locale;

/** WireGuard 설정 텍스트 처리. */
final class ConfigText {
    private ConfigText() {}

    /** VPN을 쓸 앱만 지정한다. packages가 비어 있으면 모든 앱이 VPN을 쓴다. */
    static String withApps(String config, Collection<String> packages) {
        StringBuilder out = new StringBuilder();
        for (String line : config.split("\\r?\\n")) {
            String key = line.split("=", 2)[0].trim().toLowerCase(Locale.ROOT);
            if (key.equals("includedapplications") || key.equals("excludedapplications")) continue;
            out.append(line).append('\n');
            String section = line.split("#", 2)[0].trim();
            if (section.equalsIgnoreCase("[Interface]") && !packages.isEmpty()) {
                out.append("IncludedApplications = ").append(String.join(", ", packages)).append('\n');
            }
        }
        return out.toString();
    }
}
