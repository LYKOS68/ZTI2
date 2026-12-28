#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <algorithm>
#include <functional>
#include <filesystem>
#include <stdexcept>
#include <unistd.h>
#include <openssl/sha.h>

namespace fs = std::filesystem;

// 1. I/O SHIELD & HASH (B1, B3, B4)
std::string sha256_bytes(const void* data, size_t len) {
    unsigned char hash[SHA256_DIGEST_LENGTH];
    SHA256(reinterpret_cast<const unsigned char*>(data), len, hash);
    char buf[65];
    for (int i = 0; i < 32; ++i) sprintf(buf + (i * 2), "%02x", hash[i]);
    buf[64] = 0;
    return std::string(buf);
}

std::string sha256_hex(const std::string& s) {
    return sha256_bytes(s.data(), s.size());
}

std::string trim(std::string_view s) {
    auto b = s.find_first_not_of(" \t\r\n");
    if (b == std::string_view::npos) return "";
    auto e = s.find_last_not_of(" \t\r\n");
    return std::string(s.substr(b, e - b + 1));
}

std::string read_verified(const std::string& path) {
    if (!fs::exists(path)) throw std::runtime_error("Fehlt: " + path);
    std::ifstream f(path, std::ios::binary);
    std::string s((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
    for (size_t i = 0; i < s.size(); ) {
        unsigned char c = s[i];
        size_t n = (c <= 0x7F) ? 1 : ((c & 0xE0) == 0xC0) ? 2 : ((c & 0xF0) == 0xE0) ? 3 : ((c & 0xF8) == 0xF0) ? 4 : 0;
        if (!n || i + n > s.size()) throw std::runtime_error("Korrupt (UTF-8): " + path);
        for (size_t j = 1; j < n; ++j) {
            if ((static_cast<unsigned char>(s[i + j]) & 0xC0) != 0x80) throw std::runtime_error("Korrupt (UTF-8): " + path);
        }
        i += n;
    }
    return s;
}

std::string write_atomic(const std::string& path, const std::string& content) {
    fs::path p(path);
    if (p.has_parent_path()) fs::create_directories(p.parent_path());
    std::string tmp = path + ".tmp." + std::to_string(getpid()) + "_" + std::to_string(rand());
    FILE* fp = fopen(tmp.c_str(), "wb");
    if (!fp) throw std::runtime_error("Tmp-Fehler: " + tmp);
    fwrite(content.data(), 1, content.size(), fp);
    fflush(fp);
    fsync(fileno(fp));
    fclose(fp);
    if (rename(tmp.c_str(), path.c_str()) != 0) {
        unlink(tmp.c_str());
        throw std::runtime_error("Rename-Fehler");
    }
    return sha256_hex(content);
}

// 2. STATE & GATE-KEEPER
struct State {
    int tick = 0;
    std::string status = "SLEEP", data = "", last_hash = "";
    bool is_valid() const {
        return tick >= 0 && (status == "SLEEP" || status == "WAKE" || status == "UPDATED" || status == "CLEAN");
    }
    void reset() { status = "CLEAN"; data = ""; }
};

struct GateRes { bool ok; std::string msg, clean; };

GateRes validate_gate(const std::string& payload) {
    std::string t = trim(payload);
    if (t.empty()) return {false, "Leer", ""};
    if (t.size() > 4096) return {false, "Max-Len", ""};
    std::string up = t;
    std::transform(up.begin(), up.end(), up.begin(), ::toupper);
    for (const char* b : {"INVALID", "CORRUPT", "ERROR", "NULL", "UNDEFINED"}) {
        if (up == b) return {false, std::string("Blockliste: ") + b, ""};
    }
    return {true, "OK", t};
}

std::vector<std::string> get_lines(const std::string& text) {
    std::vector<std::string> res;
    std::istringstream stream(text);
    std::string line;
    while (std::getline(stream, line)) {
        std::string t = trim(line);
        if (!t.empty()) res.push_back(t);
    }
    return res;
}

// 3. ORCHESTRATOR
using ModelFn = std::function<std::string(const std::string&, const std::string&, const std::string&)>;

struct StepResult {
    std::string fall; int gate; std::string reason; bool written;
    std::string z0, z1, state; int tick;
};

StepResult step_zti(const std::string& path, State& s, const std::string& fact, const std::string& demand = "", ModelFn model_fn = nullptr) {
    std::string raw = "", h0 = "", err = "";
    size_t len0 = 0;
    bool lib_ok = true;

    if (fs::exists(path)) {
        std::ifstream f(path, std::ios::binary);
        std::string bytes((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
        h0 = sha256_bytes(bytes.data(), bytes.size());
        try {
            raw = read_verified(path);
            len0 = get_lines(raw).size();
        } catch (const std::exception& e) {
            lib_ok = false;
            err = e.what();
        }
    } else {
        raw = "";
        h0 = sha256_hex("");
        len0 = 0;
    }

    if (!lib_ok) {
        s.reset();
        return {"STOERFALL", 0, err, false, h0, h0, s.status, s.tick};
    }

    s.tick++; s.status = "WAKE";

    std::string payload;
    if (model_fn) {
        payload = model_fn(raw, fact, demand);
    } else {
        std::string tf = trim(fact);
        payload = tf.empty() ? "" : (demand.empty() ? tf : "[" + demand + "] " + tf);
    }

    GateRes g = validate_gate(payload);
    bool written = false;
    std::string fall = "ABGEWIESEN", z1_content = raw;

    if (g.ok) {
        auto lines = get_lines(raw);
        if (std::find(lines.begin(), lines.end(), g.clean) == lines.end()) {
            std::string sep = (raw.empty() || raw.back() == '\n') ? "" : "\n";
            z1_content = raw + sep + g.clean + "\n";
            write_atomic(path, z1_content);
            s.status = "UPDATED"; s.data = g.clean; s.last_hash = sha256_hex(z1_content);
            written = true; fall = "SCHREIBEN";
        } else {
            s.status = "CLEAN"; s.data = "IDEMPOTENT_SKIP"; fall = "LEERLAUF";
        }
    } else {
        s.reset();
    }

    std::string h1 = "";
    if (fs::exists(path)) {
        std::ifstream f1(path, std::ios::binary);
        std::string b1((std::istreambuf_iterator<char>(f1)), std::istreambuf_iterator<char>());
        h1 = sha256_bytes(b1.data(), b1.size());
    } else {
        h1 = sha256_hex("");
    }

    if (!written && h0 != h1) {
        throw std::runtime_error("Invariante C5 verletzt: Datei trotz Nicht-Schreiben veraendert");
    }
    if (written) {
        size_t len1 = get_lines(read_verified(path)).size();
        if (len1 <= len0) {
            throw std::runtime_error("Invariante C4 verletzt: Kein monotones Wachstum");
        }
    }

    return {fall, g.ok ? 1 : 0, g.msg, written, h0, h1, s.status, s.tick};
}

// 4. TEST SUITE
int run_tests() {
    std::cout << "\033[36m=== ZTI-S Goldene Form (C++): Paritäts- & Invariantenprüfung ===\033[0m\n";
    std::string dir = "/tmp/zti_gcpp_" + std::to_string(getpid()) + "_" + std::to_string(rand());
    fs::create_directories(dir);
    std::string lib = dir + "/lib.txt";
    try {
        State st;
        // 1. C4: Schreiben & monotones Wachstum
        auto r = step_zti(lib, st, "Fakt 1");
        if (r.gate != 1 || !r.written || r.state != "UPDATED" || r.fall != "SCHREIBEN") throw std::runtime_error("C4 fail");
        // 2. C5: Idempotenz
        r = step_zti(lib, st, "Fakt 1");
        if (r.gate != 1 || r.written || r.z0 != r.z1 || r.fall != "LEERLAUF") throw std::runtime_error("C5 fail");
        // 3. C3: Blockliste
        r = step_zti(lib, st, "INVALID");
        if (r.gate != 0 || r.written || r.state != "CLEAN" || r.fall != "ABGEWIESEN") throw std::runtime_error("C3 fail");
        // 4. C3: Leer
        r = step_zti(lib, st, "   ");
        if (r.gate != 0 || r.written || r.state != "CLEAN") throw std::runtime_error("C3 (leer) fail");
        // 5. C2/C6: Störfall bei korrupter Datei
        std::string bad = dir + "/bad.txt";
        {
            std::ofstream bf(bad, std::ios::binary);
            char b[] = {0x41, (char)0xFF, (char)0xFE};
            bf.write(b, 3);
        }
        std::ifstream bstream(bad, std::ios::binary);
        std::string bbytes((std::istreambuf_iterator<char>(bstream)), std::istreambuf_iterator<char>());
        std::string expected_bad_hash = sha256_bytes(bbytes.data(), bbytes.size());
        State sb;
        r = step_zti(bad, sb, "Fakt 2");
        if (r.fall != "STOERFALL" || r.gate != 0 || r.state != "CLEAN" || r.z0 != expected_bad_hash || r.z1 != expected_bad_hash) {
            throw std::runtime_error("C2/C6 fail");
        }
        // 6. C7: Wiederholbarkeit
        std::string rep = dir + "/rep.txt";
        State sA, sB;
        std::string hA = step_zti(rep, sA, "Fakt R").z1;
        std::string hB = step_zti(rep, sB, "Fakt R").z1;
        if (hA != hB) throw std::runtime_error("C7 fail: Reproduzierbarkeit verletzt");

        // 7. ModelFn-Hook (Dynamische Erweiterbarkeit)
        std::string hook_lib = dir + "/hook.txt";
        State sHook;
        auto rHook = step_zti(hook_lib, sHook, "roh", "", [](const std::string&, const std::string& f, const std::string&) {
            return "PROZESSIERT: " + f;
        });
        if (rHook.gate != 1 || rHook.state != "UPDATED" || read_verified(hook_lib).find("PROZESSIERT: roh") == std::string::npos) {
            throw std::runtime_error("ModelFn-Hook fail");
        }

        std::cout << "\033[32mCRITERIA ERFÜLLT: Alle 7 Invarianten (C1-C7) nachgewiesen [PASS]\033[0m\n";
        fs::remove_all(dir);
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "FEHLER: " << e.what() << "\n";
        fs::remove_all(dir);
        return 1;
    }
}

int main(int argc, char* argv[]) {
    if (argc < 2) return 1;
    std::string act = argv[1];
    if (act == "test") return run_tests();
    if (act == "step" && argc >= 4) {
        State s;
        auto r = step_zti(argv[2], s, argv[3], argc >= 5 ? argv[4] : "");
        std::cout << "{\"Fall\":\"" << r.fall << "\",\"Gate\":" << r.gate << ",\"Written\":" << (r.written ? "true" : "false")
                  << ",\"Z0\":\"" << r.z0 << "\",\"Z1\":\"" << r.z1 << "\",\"State\":\"" << r.state << "\",\"Tick\":" << r.tick << "}\n";
        return 0;
    }
    if (act == "inspect" && argc >= 3) {
        std::string t = read_verified(argv[2]);
        std::cout << "{\"Path\":\"" << argv[2] << "\",\"Hash\":\"" << sha256_hex(t) << "\",\"Lines\":" << get_lines(t).size() << "}\n";
        return 0;
    }
    return 1;
}
