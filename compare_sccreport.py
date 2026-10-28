#!/usr/libexec/platform-python

import sys, rpm
import os, subprocess
import logging
import traceback
import argparse
import re

class CustomFormatter(logging.Formatter):
    black =    "\x1b[30;1m"
    grey =     "\x1b[30;0m"
    red =      "\x1b[31;20m"
    green =    "\x1b[32;20m"
    yellow =   "\x1b[33;20m"
    bright_red = "\x1b[91;1m"
    bold_red = "\x1b[31;1m"
    bold_green =    "\x1b[32;1m"
    bold_yellow =   "\x1b[33;1m"
    reset =    "\x1b[0m"

    # format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s (%(filename)s:%(lineno)d)"
    format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    FORMATS = {
        logging.DEBUG: black + format + reset,
        logging.INFO: bold_green + format + reset,
        logging.WARNING: bold_yellow + format + reset,
        logging.ERROR: bright_red + format + reset,
        logging.CRITICAL: bold_red + format + reset
    }

    def format(self, record):
        log_fmt = self.FORMATS.get(record.levelno)
        formatter = logging.Formatter(log_fmt)
        return formatter.format(record)

def start_logging(debug_level = False):
    """This function sets up the logging configuration for the script and writes the log to /var/log/rhuicheck.log"""

    logger = logging.getLogger(__name__)

    console_handler = logging.StreamHandler()
    color_formatter = CustomFormatter()
    console_handler.setFormatter(color_formatter)
    logger.addHandler(console_handler)
    console_handler.setLevel(logging.INFO)

    if debug_level:
        console_handler.setLevel(logging.DEBUG)
        logger.setLevel(logging.DEBUG)
    else:
        logger.setLevel(logging.CRITICAL)


    return logger


def localcompare(t1, t2):
    try:
        v1, r1 = t1
        v2, r2 = t2
        return rpm.labelCompare( ("",v1, r1), ("",v2, r2))
    except Exception as e:
        error_string = traceback.format_exc()
        logger.error(error_string)
        exit(1)



def rpm_info(filename):
    rpm_info = dict()
    logger.debug("loading file {}".format(filename))
    with open(filename) as f:
        all_lines = f.readlines()

    rpmqalast = re.compile("# /bin/rpm -qa --last")
    gpg     = re.compile("gpg-pubkey-")
    end     = re.compile("^#==")
    empty     = re.compile("^$")
 
    found = False
    lines = 1
    for line in all_lines:
         
        if rpmqalast.match(line):
            logger.debug("found {}".format(line))
            found = True
            logger.debug("line # {}".format(lines))
            continue

        if not found:
            lines += 1
            continue
            
        if gpg.match(line):
           continue

        if empty.match(line) or end.match(line):
            found = False
            break

        try: 
          # %{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}  #
          info           =  line.split(' ',1)
          (pkg, arch   ) =  info[0].rsplit('.',1)
          (pkg, release) =  pkg.rsplit('-',1)
          (name, version) = pkg.rsplit('-',1)
          rpm_info[name] = (version, release)
          # rpm_info[name] = (version, release, arch)
          logger.debug("name:{}, version:{}, release:{}, arch:{}".format(name, version, release, arch))
        except ValueError as e:
          logger.debug(line)
#          error_string = traceback.format_exc()
#          logger.error("{}\n{}".format(info[0], error_string))
          continue
        except Exception as e:
          error_string = traceback.format_exc()
          logger.error(error_string)
          exit(1)
    f.close()
    return rpm_info
   

def compare_packages():

    onlyonfirstserver = list()
    onlyonsecondserver = list()
    neweronfirstserver = list()
    neweronsecondserver = list()
    sameonboth = list()

    for key in firstserver.keys():
        try:
            logger.debug(key)
            x = localcompare(firstserver[key], secondserver[key])
            if (x == 1):
                # neweronfirstserver.append([key,"{}-{}".format(firstserver[key][0],firstserver[key][1]),"{}-{}".format(secondserver[key][0],secondserver[key][1])])
                neweronfirstserver.append("{}-{}-{}:{}-{}-{}".format(key, firstserver[key][0],firstserver[key][1],key,secondserver[key][0],secondserver[key][1]))
            if (x == 0):
                # sameonboth.append([key, "{}-{}".format(firstserver[key][0],firstserver[key][1])])
                sameonboth.append("{}-{}-{}".format(key,firstserver[key][0],firstserver[key][1]))
            if (x == -1):
                # neweronsecondserver.append([key,"{}-{}".format(firstserver[key][0],firstserver[key][1]),"{}-{}".format(secondserver[key][0],secondserver[key][1])])
                neweronsecondserver.append("{}-{}-{}:{}-{}-{}".format(key, firstserver[key][0],firstserver[key][1],key,secondserver[key][0],secondserver[key][1]))
        except KeyError:
            # onlyonfirstserver.append([key, firstserver[key]])
            onlyonfirstserver.append("{}-{}-{}".format(key,firstserver[key][0],firstserver[key][1]))
    
    for key in secondserver.keys():
        try:
            x = localcompare(firstserver[key], secondserver[key])
        except KeyError:
            # onlyonsecondserver.append([key, secondserver[key]])
            onlyonsecondserver.append("{}-{}-{}".format(key,secondserver[key][0],secondserver[key][1]))
    


    return  {
      'only-on-first' :  onlyonfirstserver,
      'only-on-second':  onlyonsecondserver,
      'newer-on-first'  :  neweronfirstserver,
      'newer-on-second' :  neweronsecondserver,
      'same-on-both'  :  sameonboth
    }

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.add_argument('--debug','-d'       , action='store_true', help='Use DEBUG level')
    parser.add_argument('--newer-on-first'   , action='store_true', help='The packages newer on the first server will be printed')
    parser.add_argument('--only-on-first'    , action='store_true', help='Only the packages on the first server will be printed')
    parser.add_argument('--newer-on-second'  , action='store_true', help='The packages newer on the second server will be printed')
    parser.add_argument('--only-on-second'   , action='store_true', help='Only the packages on the second server will be printed')
    parser.add_argument('--same-on-both'     , action='store_true', help='Packages at the same level on both severs will be printed')
    parser.add_argument('file1'     , help='Filename containing the installed RPMs from the 1st sosreport')
    parser.add_argument('file2'     , help='Filename containing the installed RPMs from the 1st sosreport')
  
    args = parser.parse_args()

    logger = start_logging(args.debug)


    newer_on_first  = args.newer_on_first
    newer_on_second = args.newer_on_second
    only_on_first   = args.only_on_first
    only_on_second  = args.only_on_second
    same_on_both    = args.same_on_both
    file1           = args.file1
    file2           = args.file2

    firstserver =  rpm_info(file1)
    secondserver = rpm_info(file2)

    results = compare_packages()
    packages = results['newer-on-first']

    if ( only_on_first ):
       packages = results['only-on-first']
    elif ( only_on_second ):
       packages = results['only-on-second']
    elif ( newer_on_first ):
       packages = results['newer-on-first']
    elif ( newer_on_second ):
       packages = results['newer-on-second']
    if ( same_on_both ):
       packages = results['same-on-both']

    for package in packages:
        print(package)

