#include "models.h"
#include "render.h"
#include <iostream>
int main(int argc, char **argv) {
    using namespace s1;
    try {
        std::map<std::string, std::string> args;
        for (int i = 1; i < argc; i += 2) {
            require(i + 1 < argc, "argument value missing");
            args[argv[i]] = argv[i + 1];
        }
        require(args.count("--install") != 0, "--install required");
        if (args.count("--scene")) return runScene(args);
        Inputs inputs(args["--install"], false, true);
        Models models(inputs);
        if (args.count("--self-test")) {
            std::cout << selfTest(models).dump() << std::endl;
            return 0;
        }
        if (args.count("--dump")) {
            Gr2 &file = models.get(inputs.named(args["--dump"]));
            std::cout << file.root().dump() << std::endl;
            return 0;
        }
        require(args.count("--vectors") != 0, "--vectors required");
        J doc = jsonFile(args["--vectors"]), out = J::object();
        out["results"] = J::array();
        out["input_hashes_verified"] = true;
        out["inputs"] = inputs.verified;
        for (size_t i = 0; i < doc["vectors"].a.size(); ++i) {
            const J &v = doc["vectors"][i];
            J row = J::object();
            row["id"] = v["id"];
            try {
                row["actual"] = models.operation(doc["family"].str(), v["input"]);
            } catch (const std::exception &e) {
                row["error"] = e.what();
            }
            out["results"].add(row);
        }
        std::cout << out.dump() << std::endl;
        return 0;
    } catch (const std::exception &e) {
        fprintf(stderr, "S1 ERROR: %s\n", e.what());
        return 1;
    }
}
