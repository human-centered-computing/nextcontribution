package org.hcc.nextcontribution;

import java.time.Clock;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;

@SpringBootApplication
public class NextContributionApplication {

    public static void main(String[] args) {
        SpringApplication.run(NextContributionApplication.class, args);
    }

    @Bean
    Clock systemUtcClock() {
        return Clock.systemUTC();
    }
}
