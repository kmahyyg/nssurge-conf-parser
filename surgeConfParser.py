#!/usr/bin/env python3
#-*- encoding: utf-8 -*-

from typing import OrderedDict
import logging

logging.basicConfig(format='[%(asctime)s LOCAL_TZ - %(levelname)s] : %(message)s',level=logging.INFO)

#
# Version 20251207/Build 9550 SurgeMac/Build 3594 SurgeiOS
#
# SurgeConfigParser is used to parse config (profile) used in NSSurge on Apple Platform
# It's INI-style configuration file but with duplicated keys and multiple values under the same key
# It also does not use standard array format, and is not compatible with TOML or any other advanced version of INI syntax
# Since INI is a very liberal format, this customized format cannot be read by Python built-in library `configparser`
#
# Note:
# - This parser only support (full-line comment) using `# `, `// `, `; ` as comment delimiter, comment will be ignored in output, end of line comment will be reserved as-is.
# - This parser will only support profile parsing, with extension ".conf", due to un
# - This parser will NOT ignore `#!` symbol for imported external configuration file, will leave it as-is.
# - This parser will IGNORE `#!MANAGED-CONFIG` due to its nature.
# - This parser disallows duplicated section names and unnamed sections.
# - This parser won't support parse attribute in value, due to its complexity and messed syntax.
#

class SurgeConfigParser(OrderedDict):
    fullConf = []

    curSection = ""
    skipTillNextSection = False
    kvSectionNames = ["General", "Host", "Proxy", "Proxy Group", "MITM"]

    # Note: "Script" section is K-V in Surge 5, but it's a list in Surge 4.
    listSectionNames = ["SSID Setting", "URL Rewrite", "Header Rewrite", "Rule", "Body Rewrite", "Map Local", "Script"]

    fullSectionNames = []
    fullSectionNames.extend(listSectionNames)
    fullSectionNames.extend(kvSectionNames)

    def __init__(self):
        super().__init__()

    def load_file(self, filepath):
        with open(filepath, 'r') as f:
            self.fullConf = f.readlines()

    def parse_conf(self):
        if len(self.fullConf) == 0:
            raise Exception("No conf file loaded!")
        else:
            for i in range(0, len(self.fullConf)):
                curLine = self.fullConf[i].strip()
                if len(curLine) == 0:
                    logging.debug("Empty line found at line " + str(i + 1))
                    continue
                if curLine.startswith("#!MANAGED-CONFIG"):
                    logging.warning("Managed Configuration detected, ignored line " + str(i + 1))
                    continue
                if curLine.startswith("#!name") or curLine.startswith("#!desc") or curLine.startswith("#!system"):
                    raise Exception("Surge Module detected, won't support. ")
                if curLine.startswith("# ") or curLine.startswith("; ") or curLine.startswith("// "):
                    logging.debug("Skipping comment line " + str(i + 1))
                    continue
                if curLine[0] == "[" and curLine[-1] == "]":
                    # current line is section mark, save to state
                    sectionKey = curLine[1:-1]
                    self.curSection = sectionKey
                    if sectionKey not in self.fullSectionNames:
                        self.skipTillNextSection = True
                        logging.error("Unsupported section found at line " + str(
                            i + 1) + ": " + sectionKey + ", skipping till next section mark")
                        continue
                    self.skipTillNextSection = False
                    if sectionKey not in self:
                        self[sectionKey] = []  # this must be list, not OrderedDict, due to feature DetachedProfile/Requirements
                        logging.info("New section found at line " + str(i + 1) + ": " + sectionKey)
                        logging.debug("Section: " + sectionKey + ", added to dict, value is default list")
                        # section mark found, go next line
                        continue
                    else:
                        raise Exception("Duplicate section found at line " + str(i + 1) + ": " + sectionKey)
                if self.skipTillNextSection:
                    logging.info("Skipping line " + str(i + 1) + " due to unsupported section found")
                    continue
                if self.curSection == "":
                    raise Exception("Unnamed section found at line " + str(i + 1) + ": " + curLine)
                else:
                    if curLine.startswith("#!"):
                        logging.warning("Found functional comment imported at line " + str(
                            i + 1) + ", if you encounter any problem, please do not report bug.")
                        self[self.curSection].append(curLine)
                        continue
                    else:
                        if self.curSection in self.kvSectionNames:
                            kv = curLine.split("=", 1)
                            self[self.curSection].append({kv[0].strip(): kv[1].strip()})
                        else:
                            self[self.curSection].append(curLine)

            logging.info("Parsing completed.")

    def dump_to_file(self, filepath):
        self.fullConf = []
        # first level key is section
        for k,v in self.items():
            self.fullConf.append("[{}]\n".format(k))
            logging.debug("Dumping section: {}".format(k))
            if k in self.kvSectionNames:
                for item in v:
                    if isinstance(item, str):
                        self.fullConf.append("{}\n".format(item))
                        continue
                    elif isinstance(item, dict):
                        self.fullConf.append("{} = {}\n".format(list(item.keys())[0], list(item.values())[0]))
                        continue
                self.fullConf.append("\n")
            elif k in self.listSectionNames:
                for item in v:
                    self.fullConf.append("{}\n".format(item))
            else:
                logging.error("Unsupported section type: {}".format(k))
        with open(filepath, 'w') as f:
            f.writelines(self.fullConf)
        logging.info("Dumped to file: {}".format(filepath))