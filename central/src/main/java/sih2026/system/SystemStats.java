package sih2026.system;

/*
 * Copyright (c) 2026 Anish Kumar Shaw
 *
 * Licensed under the MIT License.
 * See the LICENSE file in the project root for license terms.
 *
 * Original project:
 * https://github.com/anonymous6291/sih2026
 */

import org.springframework.stereotype.Service;
import oshi.SystemInfo;
import oshi.hardware.*;
import oshi.software.os.OperatingSystem;

import java.util.LinkedList;
import java.util.List;
import java.util.Locale;

@Service
public class SystemStats {

    private final SystemInfo SYSTEM_INFO = new SystemInfo();

    private SystemStats() {
    }

    private static double getCpuUsage(
            CentralProcessor cpu) {

        long[] oldTicks =
                cpu.getSystemCpuLoadTicks();

        try {
            Thread.sleep(1000);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }

        return cpu.getSystemCpuLoadBetweenTicks(
                oldTicks) * 100.0;
    }

    private static double format(double value) {

        return Double.parseDouble(String.format(
                Locale.US,
                "%.2f",
                value));
    }

    private static String formatBytes(long bytes) {

        if (bytes < 1024)
            return bytes + " B";

        if (bytes < 1024L * 1024)
            return format(bytes / 1024.0) + " KB";

        if (bytes < 1024L * 1024 * 1024)
            return format(
                    bytes / (1024.0 * 1024))
                    + " MB";

        if (bytes < 1024L * 1024 * 1024 * 1024)
            return format(
                    bytes / (1024.0 * 1024 * 1024))
                    + " GB";

        return format(
                bytes / (1024.0 * 1024 * 1024 * 1024))
                + " TB";
    }

    public Stats getStats() {

        HardwareAbstractionLayer hardware =
                SYSTEM_INFO.getHardware();

        OperatingSystem os =
                SYSTEM_INFO.getOperatingSystem();

        CentralProcessor cpu =
                hardware.getProcessor();

        GlobalMemory memory =
                hardware.getMemory();

        OsStat osStat = new OsStat(os.getFamily() + " " + os.getVersionInfo().getVersion());

        CpuStat cpuStat = new CpuStat(
                cpu.getProcessorIdentifier().getName(),
                cpu.getPhysicalProcessorCount(),
                cpu.getLogicalProcessorCount(),
                format(getCpuUsage(cpu))
        );

        long totalRam = memory.getTotal();
        long availableRam = memory.getAvailable();
        long usedRam = totalRam - availableRam;

        RamStat ramStat = new RamStat(
                formatBytes(totalRam),
                formatBytes(usedRam),
                format((usedRam * 100.0) / totalRam)
        );

        VirtualMemory virtualMemory =
                memory.getVirtualMemory();

        long swapTotal = virtualMemory.getSwapTotal();
        long swapUsed = virtualMemory.getSwapUsed();

        SwapStat swapStat = new SwapStat(
                formatBytes(swapTotal),
                formatBytes(swapUsed),
                format(swapTotal == 0 ? 0 : ((swapUsed * 100.0) / swapTotal))
        );

        List<GraphicsCard> graphicsCards =
                hardware.getGraphicsCards();

        List<GpuStat> gpuStats = new LinkedList<>();

        if (!graphicsCards.isEmpty()) {

            for (GraphicsCard gpu : graphicsCards) {

                gpuStats.add(
                        new GpuStat(
                                gpu.getName(),
                                formatBytes(gpu.getVRam())
                        )
                );
            }
        }

        long totalDisk = 0;
        long usedDisk = 0;

        for (var fs : os.getFileSystem().getFileStores()) {

            long total = fs.getTotalSpace();
            long usable = fs.getUsableSpace();

            totalDisk += total;
            usedDisk += total - usable;
        }

        DiskStat diskStat = new DiskStat(
                formatBytes(totalDisk),
                formatBytes(usedDisk),
                format(usedDisk * 100.0 / totalDisk)
        );

        /* =========================
           Network
           ========================= */

        /*long rx = 0;
        long tx = 0;

        for (NetworkIF network :
                hardware.getNetworkIFs()) {

            network.updateAttributes();

            rx += network.getBytesRecv();
            tx += network.getBytesSent();
        }

        stats.append("Network RX: ")
                .append(formatBytes(rx))
                .append("\n");

        stats.append("Network TX: ")
                .append(formatBytes(tx))
                .append("\n");*/

        NetworkStat networkStat = new NetworkStat(formatBytes(0), formatBytes(0));

        return new Stats(
                osStat,
                cpuStat,
                gpuStats,
                ramStat,
                swapStat,
                networkStat,
                diskStat
        );
    }

    private String getCode() {
        return """
                package com.example.system;
                
                import oshi.SystemInfo;
                import oshi.hardware.CentralProcessor;
                import oshi.hardware.Display;
                import oshi.hardware.GlobalMemory;
                import oshi.hardware.GraphicsCard;
                import oshi.hardware.HardwareAbstractionLayer;
                import oshi.hardware.NetworkIF;
                import oshi.hardware.VirtualMemory;
                import oshi.software.os.OperatingSystem;
                
                import java.io.BufferedReader;
                import java.io.InputStreamReader;
                import java.util.List;
                import java.util.Locale;
                
                public final class SystemStats {
                
                    private static final SystemInfo SYSTEM_INFO = new SystemInfo();
                
                    private SystemStats() {
                    }
                
                    public static String getStats() {
                
                        HardwareAbstractionLayer hardware =
                                SYSTEM_INFO.getHardware();
                
                        OperatingSystem os =
                                SYSTEM_INFO.getOperatingSystem();
                
                        CentralProcessor cpu =
                                hardware.getProcessor();
                
                        GlobalMemory memory =
                                hardware.getMemory();
                
                        StringBuilder stats = new StringBuilder();
                
                        /* =========================
                           OS
                           ========================= */
                
                        stats.append("OS: ")
                                .append(os.getFamily())
                                .append(" ")
                                .append(os.getVersionInfo().getVersion())
                                .append("\\n");
                
                        /* =========================
                           CPU
                           ========================= */
                
                        double cpuUsage = getCpuUsage(cpu);
                
                        stats.append("CPU: ")
                                .append(cpu.getProcessorIdentifier().getName())
                                .append("\\n");
                
                        stats.append("CPU Cores: ")
                                .append(cpu.getPhysicalProcessorCount())
                                .append("\\n");
                
                        stats.append("CPU Threads: ")
                                .append(cpu.getLogicalProcessorCount())
                                .append("\\n");
                
                        stats.append("CPU Usage: ")
                                .append(format(cpuUsage))
                                .append("%\\n");
                
                        /* =========================
                           RAM
                           ========================= */
                
                        long totalRam = memory.getTotal();
                        long availableRam = memory.getAvailable();
                        long usedRam = totalRam - availableRam;
                
                        double ramUsage =
                                (usedRam * 100.0) / totalRam;
                
                        stats.append("RAM: ")
                                .append(formatBytes(usedRam))
                                .append(" / ")
                                .append(formatBytes(totalRam))
                                .append("\\n");
                
                        stats.append("RAM Usage: ")
                                .append(format(ramUsage))
                                .append("%\\n");
                
                        /* =========================
                           Virtual Memory / Swap
                           ========================= */
                
                        VirtualMemory virtualMemory =
                                memory.getVirtualMemory();
                
                        stats.append("Swap: ")
                                .append(formatBytes(
                                        virtualMemory.getSwapUsed()))
                                .append(" / ")
                                .append(formatBytes(
                                        virtualMemory.getSwapTotal()))
                                .append("\\n");
                
                        /* =========================
                           GPU
                           ========================= */
                
                        List<GraphicsCard> graphicsCards =
                                hardware.getGraphicsCards();
                
                        if (graphicsCards.isEmpty()) {
                
                            stats.append("GPU: None detected\\n");
                
                        } else {
                
                            for (GraphicsCard gpu : graphicsCards) {
                
                                stats.append("GPU: ")
                                        .append(gpu.getName())
                                        .append("\\n");
                
                                stats.append("GPU VRAM: ")
                                        .append(formatBytes(
                                                gpu.getVRam()))
                                        .append("\\n");
                            }
                        }
                
                        /* =========================
                           Disk
                           ========================= */
                
                        long totalDisk = 0;
                        long usedDisk = 0;
                
                        for (var fs : os.getFileSystem().getFileStores()) {
                
                            long total = fs.getTotalSpace();
                            long usable = fs.getUsableSpace();
                
                            totalDisk += total;
                            usedDisk += total - usable;
                        }
                
                        stats.append("Disk: ")
                                .append(formatBytes(usedDisk))
                                .append(" / ")
                                .append(formatBytes(totalDisk))
                                .append("\\n");
                
                        if (totalDisk > 0) {
                
                            stats.append("Disk Usage: ")
                                    .append(format(
                                            usedDisk * 100.0 / totalDisk))
                                    .append("%\\n");
                        }
                
                        /* =========================
                           Network
                           ========================= */
                
                        long rx = 0;
                        long tx = 0;
                
                        for (NetworkIF network :
                                hardware.getNetworkIFs()) {
                
                            network.updateAttributes();
                
                            rx += network.getBytesRecv();
                            tx += network.getBytesSent();
                        }
                
                        stats.append("Network RX: ")
                                .append(formatBytes(rx))
                                .append("\\n");
                
                        stats.append("Network TX: ")
                                .append(formatBytes(tx))
                                .append("\\n");
                
                        /* =========================
                           Java
                           ========================= */
                
                        stats.append("Java: ")
                                .append(System.getProperty("java.version"))
                                .append("\\n");
                
                        return stats.toString();
                    }
                
                
                    private static double getCpuUsage(
                            CentralProcessor cpu) {
                
                        long[] oldTicks =
                                cpu.getSystemCpuLoadTicks();
                
                        try {
                            Thread.sleep(1000);
                        } catch (InterruptedException e) {
                            Thread.currentThread().interrupt();
                        }
                
                        return cpu.getSystemCpuLoadBetweenTicks(
                                oldTicks) * 100.0;
                    }
                
                
                    private static String format(double value) {
                
                        return String.format(
                                Locale.US,
                                "%.2f",
                                value);
                    }
                
                
                    private static String formatBytes(long bytes) {
                
                        if (bytes < 1024)
                            return bytes + " B";
                
                        if (bytes < 1024L * 1024)
                            return format(bytes / 1024.0) + " KB";
                
                        if (bytes < 1024L * 1024 * 1024)
                            return format(
                                    bytes / (1024.0 * 1024))
                                    + " MB";
                
                        if (bytes < 1024L * 1024 * 1024 * 1024)
                            return format(
                                    bytes / (1024.0 * 1024 * 1024))
                                    + " GB";
                
                        return format(
                                bytes / (1024.0 * 1024 * 1024 * 1024))
                                + " TB";
                    }
                }  """;
    }

    public record CpuStat(String name, int cores, int threads, double usage) {
    }

    public record NetworkStat(String upload, String download) {
    }

    public record DiskStat(String total, String used, double usage) {
    }

    public record RamStat(String total, String used, double usage) {
    }

    public record SwapStat(String total, String used, double usage) {
    }

    public record GpuStat(String name, String vram) {
    }

    public record OsStat(String name) {
    }

    public record Stats(
            OsStat os,
            CpuStat cpu,
            List<GpuStat> gpus,
            RamStat ram,
            SwapStat swap,
            NetworkStat network,
            DiskStat disk
    ) {
    }
}


