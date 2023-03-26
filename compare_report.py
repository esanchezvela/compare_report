#!/bin/python

import sys, rpm
import os, subprocess
import traceback
import argparse


def localcompare(t1, t2):
    v1, r1 = t1
    v2, r2 = t2
    return rpm.labelCompare( ("",v1, r1), ("",v2, r2))



firstserver = dict()
secondserver = dict()

with open(sys.argv[1]) as f:
    firstgroup = f.readlines()

for line in firstgroup:
    try: 
      info           =  line.split(' ',1)
      (pkg, arch   ) =  info[0].rsplit('.',1)
      (pkg, release) =  pkg.rsplit('-',1)
      (name, version) = pkg.rsplit('-',1)
      firstserver[name] = (version, release)
    except Exception as e:
      error_string = traceback.format_exc()
      print(error_string)
      exit(1)

f.close()

with open(sys.argv[2]) as f:
    secondgroup = f.readlines()

for line in secondgroup:
    try:
      info           =  line.split(' ',1)
      (pkg, arch   ) =  info[0].rsplit('.',1)
      (pkg, release) =  pkg.rsplit('-',1)
      (name, version) = pkg.rsplit('-',1)
      secondserver[name] = (version, release)
    except:
      error_string = traceback.format_exc()
      print(error_string)
      exit(1)
f.close()



def compare_packages:

    onlyonfirstserver = list()
    onlyonsecondserver = list()
    newweronfirstserver = list()
    newweronsecondserver = list()
    sameonboth = list()

    for key in firstserver.keys():
        try:
            x = localcompare(firstserver[key], secondserver[key])
            if (x == 1):
                newweronfirstserver.append([key,"{}-{}".format(firstserver[key][0],firstserver[key][1]),"{}-{}".format(secondserver[key][0],secondserver[key][1])])
            if (x == 0):
                sameonboth.append([key, "{}-{}".format(firstserver[key][0],firstserver[key][1])])
            if (x == -1):
                newweronsecondserver.append([key,"{}-{}".format(firstserver[key][0],firstserver[key][1]),"{}-{}".format(secondserver[key][0],secondserver[key][1])])
        except KeyError:
            onlyinfirstserver.append([key, firstserver[key]])
    
    for key in secondserver.keys():
        try:
            x = localcompare(firstserver[key], secondserver[key])
        except KeyError:
            onlyinsecondserver.append([key, secondserver[key]])
    


    return  {
      'only-on-first' :  onlyonfirstserver,
      'only-on-second':  onlyonsecondserver,
      'neweronfirst'  :  neweronfirstserver,
      'neweronsecond' :  neweronsecondserver,
      'same-on-both'  :  sameonboth
    }

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.add_argument('--newer-in-first'   , help='The packages newer in the first server will be printed')
    parser.add_argument('--only-in-first'    , help='Only the packages in the first server will be printed')
    parser.add_argument('--newer-in-second'  , help='The packages newer in the second server will be printed')
    parser.add_argument('--only-in-second'   , help='Only the packages in the second server will be printed')
    parser.add_argument('--same-on-both'     , help='Packages at the same level in both severs will be printed')
  
    results = compare_packages

    if ( only-on-first ):
       packages = results['only-on-first']
    elif ( only-on-second ):
       packages = results['only-on-second']
    elif ( newer-on-first ):
       packages = results['newer-on-first']
    elif ( newer-on-second ):
       packages = results['newer-on-second']
    if ( same-on-both ):
       packages = results['same-on-both']

    for package in packages:
        newpackage = "{}-{}.{}
        print(package)

