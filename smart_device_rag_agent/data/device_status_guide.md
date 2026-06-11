# 设备状态字段说明

## online_status

字段含义：设备当前在线状态。

取值：
- online：设备在线，可以正常通信。
- offline：设备离线，App 无法实时控制设备。
- unstable：设备连接不稳定，可能出现延迟或频繁掉线。

处理建议：
- 如果 online_status 为 offline，应优先排查供电、网关状态、网络连接和最近一次在线时间。
- 如果 online_status 为 unstable，应优先排查信号强度、设备距离和网关位置。

## signal_strength

字段含义：设备与网关之间的无线信号强度。

取值：
- strong：信号良好。
- medium：信号一般，通常可以使用。
- weak：信号较弱，可能导致离线或响应延迟。

处理建议：
如果 signal_strength 为 weak，应优先建议用户缩短设备与网关距离，减少墙体遮挡，并检查网关位置。

## battery_level

字段含义：电池设备当前剩余电量百分比。非电池设备该字段可以为空。

处理建议：
- 如果 battery_level 低于 20，应建议用户更换电池。
- 如果设备更换电池后仍显示低电量，应建议用户重新绑定设备或提交工单。

## recent_event

字段含义：设备最近一次上报的事件。

常见事件：
- Wi-Fi reconnect failed after firmware update：固件升级后 Wi-Fi 重连失败。
- Low battery warning reported twice in 24 hours：24 小时内两次上报低电量。
- No abnormal event：没有明显异常事件。
