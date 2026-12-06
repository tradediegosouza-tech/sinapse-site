#!/bin/bash
# Sinapse 06/12: bloqueia o IP que atacou (68.164.4.30). Temporario: sai do site depois de usado.
IP=68.164.4.30
IPT=$(command -v iptables)
echo "== ANTES"; $IPT -S DOCKER-USER 2>&1 | grep -c "$IP"; $IPT -S INPUT | grep -c "$IP"
$IPT -C DOCKER-USER -s $IP -j DROP 2>/dev/null || $IPT -I DOCKER-USER -s $IP -j DROP
$IPT -C INPUT -s $IP -j DROP 2>/dev/null || $IPT -I INPUT -s $IP -j DROP
LINHA="@reboot sleep 90 && $IPT -I DOCKER-USER -s $IP -j DROP && $IPT -I INPUT -s $IP -j DROP"
crontab -l 2>/dev/null | grep -qF "$IP" || (crontab -l 2>/dev/null; echo "$LINHA") | crontab -
echo "== DEPOIS"; $IPT -S DOCKER-USER | grep "$IP"; $IPT -S INPUT | grep "$IP"; crontab -l | grep "$IP"
curl -s -o /dev/null -w "n8n healthz: %{http_code}\n" https://n8n.produtodesaude.com.br/healthz
echo "OK BLOQUEIO $IP"
