# How to install on AKYLAI


## 1. Turn the Akylai on 
- Plug for charging (wait until photo appear)
- Press "Orange button"  for 2 seconds (```Akylay-Config``` wifi point appears)
- Connect to that wifi
- Use ```ssh root@192.168.1.1 ``` 
    - password ```imx8mp```

## 2. Pass the new wifi configs 
- On terminal  
```wpa_passphrase {WiFi_name} {Wifi_password} >  /etc/  wpa_supplicant.conf```
    - Example ```wpa_passphrase RedmiNote11 gsgdgusbavagshdb >  /etc/wpa_supplicant.conf ```

- Check that all configs are correct 

  ```cat /etc/wpa_supplicant.conf```
- Reboot 

## 3. Connect to AKYLAI speaker 
- [WARNING] The Router could cnahge the ip address 
- Find the ip address via ```ifconfig -a```
- Use ```ssh root@{ip_address} ``` 
    - password ```imx8mp```

- Create folder ```akylai``` on root 
    - ```/root/akylai```
- unzip this git repo to ```akylai``` folder
- [WARNING] DO NOT CHANGE NAME OF ```run_always.py``` Python script 

## 4. Testing 
- Use ``` python run_always.py```

## 5. Different scripts for testing audio
- ``` python utils/recording.py ```
- ``` python utils/play_greetings.py ```
- ``` python send_file.py ```

reed