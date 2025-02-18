#!/usr/libexec/platform-python

import sys, rpm
import os, subprocess
import traceback
import argparse
import re


def localcompare(t1, t2):
    v1, r1 = t1
    v2, r2 = t2
    return rpm.labelCompare( ("",v1, r1), ("",v2, r2))


def rpm_info(filename):
    rpm_info = dict()
    with open(filename) as f:
        all_lines = f.readlines()
    
    for line in all_lines:
        try: 
          info           =  line.split(' ',1)
          (pkg, arch   ) =  info[0].rsplit('.',1)
          (pkg, release) =  pkg.rsplit('-',1)
          (name, version) = pkg.rsplit('-',1)
          rpm_info[name] = (version, release)
        except ValueError as e:
          error_string = traceback.format_exc()
          print("{}\n{}".format(info[0], error_string))
          continue
        except Exception as e:
          error_string = traceback.format_exc()
          print(error_string)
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
    parser.add_argument('--newer-on-first'   , action='store_true', help='The packages newer on the first server will be printed')
    parser.add_argument('--only-on-first'    , action='store_true', help='Only the packages on the first server will be printed')
    parser.add_argument('--newer-on-second'  , action='store_true', help='The packages newer on the second server will be printed')
    parser.add_argument('--only-on-second'   , action='store_true', help='Only the packages on the second server will be printed')
    parser.add_argument('--same-on-both'     , action='store_true', help='Packages at the same level on both severs will be printed')
    parser.add_argument('file1'     , help='Filename containing the installed RPMs from the 1st sosreport')
    parser.add_argument('file2'     , help='Filename containing the installed RPMs from the 1st sosreport')
  
    args = parser.parse_args()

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

