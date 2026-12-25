package kr.personal.vpn;

import static org.junit.Assert.assertEquals;

import java.util.List;
import org.junit.Test;

public class ConfigTextTest {
    @Test public void addsAppsToInterfaceSection() {
        assertEquals("[Interface]\nIncludedApplications = a.b, c.d\nMTU = 1280\n[Peer]\n",
                ConfigText.withApps("[Interface]\r\nMTU = 1280\r\n[Peer]", List.of("a.b", "c.d")));
    }

    @Test public void replacesExistingFilters() {
        assertEquals("[Interface] # x\nIncludedApplications = new\n",
                ConfigText.withApps("[Interface] # x\nExcludedApplications=old\nincludedapplications = old2", List.of("new")));
    }

    @Test public void noSelectionMeansAllApps() {
        assertEquals("[Interface]\nMTU = 1280\n",
                ConfigText.withApps("[Interface]\nIncludedApplications = old\nMTU = 1280", List.of()));
    }
}
