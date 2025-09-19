#!/bin/env python3

from subprocess import Popen, PIPE
import json
import pexpect
from os import mkdir, path, environ
from os.path import isdir
from getpass import getpass
import random

# IBC Addresses on Osmosis
DVPN           = "ibc/9712DBB13B9631EDFA9BF61B55F1B2D290B2ADB67E3A4EB3A875F3B6081B3B84"
USDC           = "ibc/498A0751C798A0D9A389AA3691123DADA57DAA4FE165D5C75894505B876BA6E4"
OSMO           = "uosmo"
POOL_DVPN_USDC = 1471
POOL_DVPN_OSMO = 5
NODE           = "https://osmosis-rpc.polkachu.com:443"
SATOSHI        = 1000000
USER           = environ['SUDO_USER'] if 'SUDO_USER' in environ else environ['USER']
KEYRINGDIR     = path.join(path.expanduser('~' + USER), '.osmosisd')
SWAPDIR        = path.join(path.expanduser('~' + USER), '.osmosis-swaps')
MINTSCAN       = "https://www.mintscan.io/osmosis/tx/"
OSMOSISD       = "osmosisd-25.2.0-linux-amd64"

class OsmoSwap():
    
    def __init__(self):
        if not isdir(SWAPDIR):
            mkdir(SWAPDIR)
        
        self.swap_cmd = "%s tx gamm swap-exact-amount-in %s%s %s --swap-route-denoms %s --swap-route-pool-ids %s --fees %s%s --node %s --from '%s' --keyring-backend file --keyring-dir %s --chain-id osmosis-1 --yes "
        self.swap_rate = "%s q gamm estimate-swap-exact-amount-in %s %s %s%s --swap-route-denoms %s --swap-route-pool-ids %s  --node %s --output json"
        self.add_seed = "%s keys add --recover %s --keyring-backend file --keyring-dir %s"
        self.balance_cmd = "%s q bank balances %s --node %s --output json | jq"
        
    def get_balances(self, addr):
        balance_cmd = self.balance_cmd % (OSMOSISD, addr, NODE)
        
        proc = Popen(balance_cmd, shell=True, stdout=PIPE, stderr=PIPE)
        
        stdout,stderr = proc.communicate()
        
        balancesDict = json.loads(stdout.decode('utf-8'))
        
        for b in balancesDict['balances']:
            if b['denom'] == DVPN:
                balance = round(float(int(b['amount']) / SATOSHI),6)
                print(f"{balance} dvpn")
            elif b['denom'] == USDC:
                balance = round(float(int(b['amount']) / SATOSHI),6)
                print(f"{balance} usdc")
            else:
                balance = round(float(int(b['amount']) / SATOSHI),6)
                print(f"{balance} osmo")
                
        print(" ")
                
    def AddSeedToOsmosisKeyring(self, PASSWORD, seed, wallet_name):
        seed_cmd = self.add_seed % (OSMOSISD, wallet_name, KEYRINGDIR)
        ofile = open(path.join(SWAPDIR, "swap.log"), "ab+")
        
        try:
            child = pexpect.spawn(seed_cmd)
            child.logfile = ofile
            child.expect("Enter*")
            child.sendline(seed)
            child.expect("Enter*")
            child.sendline(PASSWORD)
            child.expect(pexpect.EOF)

            ofile.flush()
            ofile.close()
        except Exception as e:
            print(f"Some error: {str(e)}")
            
    def __add_tx_url(self):
        LogFile = open(path.join(SWAPDIR, "swap.log"), "r") 
        logs = LogFile.readlines()
        LogFile.close()
        LogFile = open(path.join(SWAPDIR, "swap.log"), "a+")
        tx_hash = logs[-1].split(':')[-1].rstrip().lstrip()
        LogFile.write(MINTSCAN + tx_hash + '\n')
        LogFile.flush()
        LogFile.close()
    
        
    def get_swap_rate(self, addr, pool_id, amt, DVPN_TO_USDC: bool = False, USDC_TO_DVPN: bool = False, DVPN_TO_OSMO: bool = False):
        
        if pool_id == POOL_DVPN_USDC:
            if DVPN_TO_USDC:
                new_swap_rate_cmd = self.swap_rate % (OSMOSISD, pool_id, addr, amt, DVPN, USDC, pool_id, NODE)
                proc = Popen(new_swap_rate_cmd, shell=True, stdout=PIPE, stderr=PIPE)
                
                stdout, stderr = proc.communicate()
                
                swap_rate = json.loads(stdout.decode('utf-8'))
                print(stderr.decode('utf-8'))
                return swap_rate
            elif USDC_TO_DVPN:
                new_swap_rate_cmd = self.swap_rate % (OSMOSISD, pool_id, addr, amt, USDC, DVPN, pool_id, NODE)
                proc = Popen(new_swap_rate_cmd, shell=True, stdout=PIPE, stderr=PIPE)
                
                stdout, stderr = proc.communicate()
                
                swap_rate = json.loads(stdout.decode('utf-8'))
                print(stderr.decode('utf-8'))
                return swap_rate
        else:
            
            new_swap_rate_cmd = self.swap_rate % (OSMOSISD, pool_id, addr, amt, DVPN, OSMO, pool_id, NODE)
            proc = Popen(new_swap_rate_cmd, shell=True, stdout=PIPE, stderr=PIPE)
            
            stdout, stderr = proc.communicate()
            print(stdout.decode('utf-8'))
            swap_rate = json.loads(stdout.decode('utf-8'))
            print(stderr.decode('utf-8'))
            return swap_rate
    def perform_swap(self, wallet_name, PASSWORD, pool_id, amt, swap_min, DVPN_TO_USDC: bool = False, USDC_TO_DVPN: bool = False, DVPN_TO_OSMO: bool = False):
        ofile = open(path.join(SWAPDIR, "swap.log"), "ab+")
        fee = str(random.randint(3000, 6000))
        gas = str(random.randint(200000, 314160))
        if DVPN_TO_USDC:
            new_swap_cmd = self.swap_cmd % (OSMOSISD,amt, DVPN, swap_min, USDC, pool_id, fee, OSMO, NODE, wallet_name, KEYRINGDIR)
            new_swap_cmd = new_swap_cmd + "--gas %s" % gas
            try:
                child = pexpect.spawn(new_swap_cmd)
                child.logfile = ofile
                child.expect("Enter*")
                child.sendline(PASSWORD)
                child.expect(pexpect.EOF)
    
                ofile.flush()
                ofile.close()
            except Exception as e:
                print(f"Some error: {str(e)}")
            
            self.__add_tx_url()
                          
        elif USDC_TO_DVPN:
            new_swap_cmd = self.swap_cmd % (OSMOSISD, amt, USDC, swap_min, DVPN, pool_id,fee, OSMO, NODE, wallet_name, KEYRINGDIR)
            new_swap_cmd = new_swap_cmd + "--gas %s" % gas
            try:
                child = pexpect.spawn(new_swap_cmd)
                child.logfile = ofile
    
                child.expect("Enter*")
                child.sendline(PASSWORD)
                child.expect(pexpect.EOF)
    
                ofile.flush()
                ofile.close()
            except Exception as e:
                print(f"Some error: {str(e)}")
                
            self.__add_tx_url()
                
        elif DVPN_TO_OSMO:
            fee = str(random.randint(1300000, 3600000))
            new_swap_cmd = self.swap_cmd % (OSMOSISD, amt, DVPN, swap_min, OSMO, pool_id, fee, DVPN, NODE, wallet_name, KEYRINGDIR)
            new_swap_cmd = new_swap_cmd + "--gas %s" % gas
            try:
                child = pexpect.spawn(new_swap_cmd)
                child.logfile = ofile
    
                child.expect("Enter*")
                child.sendline(PASSWORD)
                child.expect(pexpect.EOF)
    
                ofile.flush()
                ofile.close()
            except Exception as e:
                print(f"Some error: {str(e)}")
                
            self.__add_tx_url()
                
if __name__ == "__main__":
    
    addr = "osmo1satejgrmtpfvxexh3epf90ww4uaadrdc9x82cy"
    os = OsmoSwap()
    wallet_password = getpass("Enter your Osmosis keyring password: ")
    while True:
        print("PyOsmoSwap LE - v0.1 - by freQniK\n")
        print("1. Swap from DVPN -> USDC")
        print("2. Swap from USDC -> DVPN")
        print('3. Swap from DVPN -> OSMO')
        print('4. Get Balance')
        print('5. Add Wallet')
        print("6. View Log")
        print("7. Exit")
        choice = int(input("Enter Option: "))
        if choice == 1:
            #addr = input("Enter OSMO wallet address: ")
            amt  = input("Enter DVPN amt to swap: ")
            
            rate = os.get_swap_rate(addr, POOL_DVPN_USDC, int(float(amt)*SATOSHI), DVPN_TO_USDC=True)
            uusdc = int(rate['token_out_amount'])
            print(f"Minimum swap rate:")
            usdc = round(float(int(uusdc)/SATOSHI),6)
            print(f"{amt}dvpn -> {usdc}usdc")
            wallet_name = input("Enter your wallet name: ")
            #wallet_password = getpass("Enter your Osmosis keyring password: ")
            os.perform_swap(wallet_name, wallet_password, POOL_DVPN_USDC, int(float(amt)*SATOSHI), uusdc - 15, DVPN_TO_USDC = True)
        elif choice == 2:
            #addr = input("Enter OSMO wallet address: ")
            amt  = input("Enter USDC amt to swap: ")
            
            rate = os.get_swap_rate(addr, POOL_DVPN_USDC, int(float(amt)*SATOSHI), USDC_TO_DVPN=True)
            udvpn = int(rate['token_out_amount'])
            print(f"Minimum swap rate:")
            dvpn = round(float(int(udvpn)/SATOSHI),6)
            print(f"{amt}usdc -> {dvpn}dvpn")
            wallet_name = input("Enter your wallet name: ")
            #wallet_password = getpass("Enter your Osmosis keyring password: ")
            os.perform_swap(wallet_name, wallet_password, POOL_DVPN_USDC, int(float(amt)*SATOSHI), udvpn - 15, USDC_TO_DVPN = True)
            
        elif choice == 3:
            #addr = input("Enter OSMO wallet address: ")
            amt  = input("Enter DVPN amt to swap: ")
            
            rate = os.get_swap_rate(addr, POOL_DVPN_OSMO, int(float(amt)*SATOSHI), DVPN_TO_OSMO=True)
            uosmo = int(rate['token_out_amount'])
            print(f"Minimum swap rate:")
            osmo = round(float(int(uosmo)/SATOSHI),6)
            print(f"{amt}dvpn -> {osmo}osmo")
            wallet_name = input("Enter your wallet name: ")
            
            os.perform_swap(wallet_name, wallet_password, POOL_DVPN_OSMO, int(float(amt)*SATOSHI), uosmo - 15, DVPN_TO_OSMO = True)
            
        elif choice == 4:
            address = input("Enter OSMO address: ")
            
            os.get_balances(address)
        elif choice == 5:
            seed = getpass("Enter mnemonic: ")
            wallet_name = input("Enter Wallet Name: ")
            os.AddSeedToOsmosisKeyring(wallet_password, seed, wallet_name)
        elif choice == 6:
            readLogCMD = ['cat', path.join(SWAPDIR, "swap.log")]
            proc = Popen(readLogCMD)
            
            stdout,stderr = proc.communicate()
            
        else:
            break